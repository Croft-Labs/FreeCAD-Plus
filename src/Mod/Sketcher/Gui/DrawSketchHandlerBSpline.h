/***************************************************************************
 *   Copyright (c) 2022 Abdullah Tahiri <abdullah.tahiri.yo@gmail.com>     *
 *                                                                         *
 *   This file is part of the FreeCAD CAx development system.              *
 *                                                                         *
 *   This library is free software; you can redistribute it and/or         *
 *   modify it under the terms of the GNU Library General Public           *
 *   License as published by the Free Software Foundation; either          *
 *   version 2 of the License, or (at your option) any later version.      *
 *                                                                         *
 *   This library  is distributed in the hope that it will be useful,      *
 *   but WITHOUT ANY WARRANTY; without even the implied warranty of        *
 *   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the         *
 *   GNU Library General Public License for more details.                  *
 *                                                                         *
 *   You should have received a copy of the GNU Library General Public     *
 *   License along with this library; see the file COPYING.LIB. If not,    *
 *   write to the Free Software Foundation, Inc., 59 Temple Place,         *
 *   Suite 330, Boston, MA  02111-1307, USA                                *
 *                                                                         *
 ***************************************************************************/

#ifndef SKETCHERGUI_DrawSketchHandlerBSpline_H
#define SKETCHERGUI_DrawSketchHandlerBSpline_H

#include <numeric>
#include <map>
#include <utility>

#include <algorithm>
#include <functional>
#include <QApplication>
#include <QButtonGroup>
#include <QCheckBox>
#include <QComboBox>
#include <QCursor>
#include <QHBoxLayout>
#include <QLabel>
#include <QListWidget>
#include <QMouseEvent>
#include <QMenu>
#include <QPushButton>
#include <QRadioButton>
#include <QShortcut>
#include <QKeyEvent>
#include <QSignalBlocker>
#include <QTimer>
#include <QVBoxLayout>

#include <Gui/BitmapFactory.h>
#include <Gui/Notifications.h>
#include <Gui/Command.h>
#include <Gui/CommandT.h>
#include <Gui/InputHint.h>
#include <Mod/Part/App/GeometryDefaultExtension.h>
#include <Mod/Sketcher/App/SketchObject.h>

#include "DrawSketchDefaultWidgetController.h"
#include "DrawSketchControllableHandler.h"
#include "BSplineThroughPoints.h"

#include "GeometryCreationMode.h"
#include "Utils.h"


namespace SketcherGui
{

extern GeometryCreationMode geometryCreationMode;  // defined in CommandCreateGeo.cpp

class DrawSketchHandlerBSpline;

namespace ConstructionMethods
{
enum class BSplineConstructionMethod
{
    ControlPoints,
    Knots,
    End  // Must be the last one
};
}  // namespace ConstructionMethods

using DSHBSplineController = DrawSketchDefaultWidgetController<
    DrawSketchHandlerBSpline,
    /*SelectModeT*/ StateMachines::TwoSeekEnd,
    /*PAutoConstraintSize =*/2,
    /*OnViewParametersT =*/OnViewParameters<4, 4>,  // NOLINT
    /*WidgetParametersT =*/WidgetParameters<1, 1>,  // NOLINT
    /*WidgetCheckboxesT =*/WidgetCheckboxes<1, 1>,  // NOLINT
    /*WidgetComboboxesT =*/WidgetComboboxes<1, 1>,  // NOLINT
    ConstructionMethods::BSplineConstructionMethod,
    /*bool PFirstComboboxIsConstructionMethod =*/true>;

using DSHBSplineControllerBase = DSHBSplineController::ControllerBase;

using DrawSketchHandlerBSplineBase = DrawSketchControllableHandler<DSHBSplineController>;

class BSplineCreationWidget: public SketcherToolDefaultWidget
{
public:
    BSplineCreationWidget()
    {
        auto* modeRow = new QHBoxLayout;
        auto* modes = new QButtonGroup(this);
        auto addMode = [&](int id, const QString& title) {
            auto* button = new QRadioButton(title, this);
            modes->addButton(button, id);
            modeRow->addWidget(button);
        };
        addMode(1, tr("Through points"));
        addMode(0, tr("By poles"));
        modeGroup = modes;
        static_cast<QVBoxLayout*>(layout())->insertLayout(0, modeRow);
        if (auto* notice = findChild<QLabel*>(QStringLiteral("notice"))) {
            notice->setWordWrap(true);
            notice->setSizePolicy(QSizePolicy::Ignored, QSizePolicy::Preferred);
        }

        points = new QListWidget(this);
        points->setObjectName(QStringLiteral("BSplineCreationPoints"));
        points->setAccessibleName(tr("B-spline points"));
        points->setMaximumHeight(220);
        points->setToolTip(tr("Drag a row onto another row to change point order without moving the points."));
        layout()->addWidget(points);
        showPrevious = new QCheckBox(tr("Show previous curve"), this);
        showPrevious->setObjectName(QStringLiteral("BSplineShowPrevious"));
        layout()->addWidget(showPrevious);
        remove = new QPushButton(tr("Delete selected point"), this);
        remove->setObjectName(QStringLiteral("BSplineDeletePoint"));
        up = new QPushButton(tr("Move up"), this);
        down = new QPushButton(tr("Move down"), this);
        up->setObjectName(QStringLiteral("BSplineMoveUp"));
        down->setObjectName(QStringLiteral("BSplineMoveDown"));
        auto* actions = new QHBoxLayout;
        actions->addWidget(up);
        actions->addWidget(down);
        actions->addWidget(remove);
        static_cast<QVBoxLayout*>(layout())->addLayout(actions);
        points->viewport()->installEventFilter(this);
        pointType = new QComboBox(this);
        pointType->setObjectName(QStringLiteral("BSplinePointType"));
        layout()->addWidget(pointType);
        directionRow = new QWidget(this);
        auto* relation = new QHBoxLayout(directionRow);
        relation->setContentsMargins(0, 0, 0, 0);
        auto* label = new QLabel(tr("Direction"), directionRow);
        direction = new QComboBox(directionRow);
        direction->setObjectName(QStringLiteral("BSplineDirection"));
        label->setBuddy(direction);
        relation->addWidget(label);
        relation->addWidget(direction, 1);
        layout()->addWidget(directionRow);
        showHandles = new QCheckBox(tr("Show tangent handles"), this);
        showHandles->setObjectName(QStringLiteral("BSplineShowHandles"));
        layout()->addWidget(showHandles);
        autoTangents = new QCheckBox(tr("Auto-adjust tangents"), this);
        autoTangents->setObjectName(QStringLiteral("BSplineAutoTangents"));
        layout()->addWidget(autoTangents);

        auto* completion = new QHBoxLayout;
        cancel = new QPushButton(tr("Cancel"), this);
        done = new QPushButton(tr("Finish B-spline"), this);
        done->setObjectName(QStringLiteral("BSplineFinish"));
        completion->addStretch();
        completion->addWidget(cancel);
        completion->addWidget(done);
        static_cast<QVBoxLayout*>(layout())->addLayout(completion);

        points->installEventFilter(this);
        auto* cancelKey = new QShortcut(QKeySequence(Qt::Key_Escape), this);
        cancelKey->setContext(Qt::WidgetWithChildrenShortcut);
        connect(cancelKey, &QShortcut::activated, cancel, &QPushButton::click);
    }

    bool eventFilter(QObject* watched, QEvent* event) override
    {
        // Keep row drags local to the sketch task. The list handles selection
        // and autoscroll. Only a release inside the list changes the draft.
        if (reorderable && watched == points->viewport()) {
            if (event->type() == QEvent::MouseButtonPress) {
                auto* mouse = static_cast<QMouseEvent*>(event);
                pressPosition = mouse->pos();
                dragRow = mouse->button() == Qt::LeftButton ? points->indexAt(pressPosition).row() : -1;
            }
            else if (event->type() == QEvent::MouseButtonRelease && dragRow >= 0) {
                auto* mouse = static_cast<QMouseEvent*>(event);
                const int from = std::exchange(dragRow, -1);
                const int to = points->indexAt(mouse->pos()).row();
                if (mouse->button() == Qt::LeftButton && to >= 0 && from != to
                    && (mouse->pos() - pressPosition).manhattanLength() >= QApplication::startDragDistance()) {
                    points->model()->moveRow({}, from, {}, to > from ? to + 1 : to);
                }
            }
        }
        if (watched == points
            && (event->type() == QEvent::ShortcutOverride || event->type() == QEvent::KeyPress)
            && static_cast<QKeyEvent*>(event)->key() == Qt::Key_Delete) {
            event->accept();
            if (event->type() == QEvent::KeyPress) {
                remove->click();
            }
            return true;
        }
        return SketcherToolDefaultWidget::eventFilter(watched, event);
    }

    int dragRow = -1;
    QPoint pressPosition;
    bool reorderable = false;
    QButtonGroup* modeGroup;
    QListWidget* points;
    QPushButton* up;
    QPushButton* down;
    QPushButton* remove;
    QPushButton* cancel;
    QPushButton* done;
    QComboBox* pointType;
    QWidget* directionRow;
    QComboBox* direction;
    QCheckBox* showPrevious;
    QCheckBox* showHandles;
    QCheckBox* autoTangents;
};

class DrawSketchHandlerBSpline: public DrawSketchHandlerBSplineBase
{
    Q_DECLARE_TR_FUNCTIONS(SketcherGui::DrawSketchHandlerBSpline)

    friend DSHBSplineController;
    friend DSHBSplineControllerBase;

public:
    explicit DrawSketchHandlerBSpline(
        ConstructionMethod constrMethod = ConstructionMethod::ControlPoints,
        bool periodic = false
    )
        : DrawSketchHandlerBSplineBase(constrMethod)
        , SplineDegree(3)
        , periodic(periodic)
        , prevCursorPosition(Base::Vector2d())
        , resetSeekSecond(false)
        , useCreationPanel(qApp->property("FreeCADPlusSplineCreation").toBool())
    {}

    DrawSketchHandlerBSpline(int index, const Part::GeomBSplineCurve& spline, bool hasControlPoles)
        : DrawSketchHandlerBSpline(ConstructionMethod::ControlPoints, spline.isPeriodic())
    {
        throughPoints = false;  // Restore the representation of the selected curve.
        editIndex = index;
        originalSpline.reset(static_cast<Part::GeomBSplineCurve*>(spline.clone()));
        for (const auto& pole : spline.getPoles()) {
            points.emplace_back(pole.x, pole.y);
        }
        // Restore can retain a rational OCCT representation even for unit weights.
        // Only uniform weights permit polynomial through-point editing.
        const auto weights = spline.getWeights();
        canUseThroughPoints = !periodic && spline.getDegree() <= 3
            && std::adjacent_find(weights.begin(), weights.end(), std::not_equal_to<>()) == weights.end();
        // The saved anchors are poles 0, 3, ... of the piecewise cubic. Read
        // their live coordinates so solver updates survive editing and reload.
        // Only infer the mode for legacy curves or changed topology.
        const auto count = savedAnchorCount(spline);
        const bool preferThrough = count == spline.countKnots()
            || (count != 0 && (!hasControlPoles || spline.countKnots() > 2));
        if (canUseThroughPoints && spline.getDegree() == 3 && spline.countKnots() >= 2
            && preferThrough) {
            const auto mults = spline.getMultiplicities();
            if (std::all_of(mults.begin() + 1, mults.end() - 1, [](int m) { return m == 3; })) {
                readThroughSpline(spline);
                initialThroughPoints = true;
            }
        }
    }

    void deactivated() override
    {
        if (originalSpline) {
            sketchgui->setPatternPreviewHidden({}, {});
        }
    }

    void activated() override
    {
        DrawSketchHandlerBSplineBase::activated();
        if (originalSpline && !showPreviousCurve) {
            // Hide only the saved curve in the edit view. Keep its solver geometry intact.
            sketchgui->setPatternPreviewHidden({editIndex}, {});
        }
        if (useCreationPanel) {
            continuousMode = false;
        }
        else {
            Gui::Command::openCommand(QT_TRANSLATE_NOOP("Command", "Add Sketch B-Spline"));
        }
    }

private:
    void updateDataAndDrawToPosition(Base::Vector2d onSketchPos) override
    {
        prevCursorPosition = onSketchPos;

        if (useCreationPanel) {
            if (tangentDrag) {
                moveTangent(onSketchPos);
            }
            else if (draggingPoint) {
                moveDraftPoint(onSketchPos);
            }
            else if (!originalSpline) {
                auto& suggestions = sugConstraints[points.empty() ? 0 : 1];
                if (pickControl(onSketchPos).row >= 0) {
                    suggestions.clear();
                }
                else {
                    seekAndRenderAutoConstraint(suggestions, onSketchPos, Base::Vector2d());
                }
            }
            return;
        }

        switch (state()) {
            case SelectMode::SeekFirst: {
                toolWidgetManager.drawPositionAtCursor(onSketchPos);

                seekAndRenderAutoConstraint(sugConstraints[0], onSketchPos, Base::Vector2d(0.f, 0.f));
            } break;
            case SelectMode::SeekSecond: {
                toolWidgetManager.drawDirectionAtCursor(onSketchPos, getLastPoint());

                try {
                    CreateAndDrawShapeGeometry();
                }
                catch (const Base::ValueError&) {
                }  // equal points while hovering raise an objection that can be safely ignored

                seekAndRenderAutoConstraint(sugConstraints[1], onSketchPos, Base::Vector2d(0.f, 0.f));
            } break;
            default:
                break;
        }
    }

    void executeCommands() override
    {
        if (geoIds.size() == 1) {
            // if we just have one point and we can not close anything
            Gui::Command::abortCommand();
            return;
        }

        try {
            if (constructionMethod() == ConstructionMethod::ControlPoints) {
                createShape(false);

                commandAddShapeGeometryAndConstraints();

                int currentgeoid = getHighestCurveIndex();
                if (useCreationPanel && !periodic) {
                    rememberCreationMode(currentgeoid);
                }

                // autoconstraints were added to the circles of the poles or knots, which is ok
                // because they must go to the right position, or the user will freak-out if they
                // appear out of the autoconstrained position. However, autoconstraints on the first
                // and last pole/knot, in normal non-periodic b-splines (with appropriate endpoint
                // knot multiplicity) as the ones created by this tool are intended for the b-spline
                // endpoints, and not for the poles/knots, so here we retrieve any autoconstraint on
                // those poles/knots center and mangle it to the endpoint.
                if (!periodic) {
                    for (auto& constr : sketchgui->getSketchObject()->Constraints.getValues()) {
                        if (constr->First == geoIds[0]
                            && constr->FirstPos == Sketcher::PointPos::mid) {
                            constr->First = currentgeoid;
                            constr->FirstPos = Sketcher::PointPos::start;
                        }
                        else if (constr->First == geoIds.back()
                                 && constr->FirstPos == Sketcher::PointPos::mid) {
                            constr->First = currentgeoid;
                            constr->FirstPos = Sketcher::PointPos::end;
                        }
                    }
                }

                // Constraint pole/knot circles to B-spline.
                std::stringstream cstream;
                cstream << "conList = []\n";

                for (size_t i = 0; i < geoIds.size(); i++) {
                    cstream << "conList.append(Sketcher.Constraint('InternalAlignment:Sketcher::"
                               "BSplineControlPoint',"
                            << geoIds[0] + i << "," << static_cast<int>(Sketcher::PointPos::mid)
                            << "," << currentgeoid << "," << i << "))\n";
                }

                cstream << Gui::Command::getObjectCmd(sketchgui->getObject())
                        << ".addConstraint(conList)\n"
                        << "del conList\n";

                Gui::Command::doCommand(Gui::Command::Doc, cstream.str().c_str());

                // for showing the knots on creation
                Gui::cmdAppObjectArgs(sketchgui->getObject(), "exposeInternalGeometry(%d)", currentgeoid);
            }
            else {
                int myDegree = 3;

                if (!periodic) {
                    // FIXME: This is hardcoded until degree can be changed
                    multiplicities.front() = myDegree + 1;
                    multiplicities.back() = myDegree + 1;
                }

                std::vector<std::stringstream> streams;

                // Create subsets of points between C0 knots.
                // The first point
                streams.emplace_back();
                streams.back() << "App.Vector(" << points.front().x << "," << points.front().y
                               << "),";
                // Middle points
                for (size_t i = 1; i < points.size() - 1; ++i) {
                    streams.back() << "App.Vector(" << points[i].x << "," << points[i].y << "),";
                    if (multiplicities[i] >= myDegree) {
                        streams.emplace_back();
                        streams.back() << "App.Vector(" << points[i].x << "," << points[i].y << "),";
                    }
                }
                // The last point
                streams.back() << "App.Vector(" << points.back().x << "," << points.back().y << "),";

                // Note the plural of plurals. Each element is a separate sequence.
                std::vector<std::string> controlpointses;
                controlpointses.reserve(streams.size());
                for (auto& stream : streams) {
                    controlpointses.emplace_back(stream.str());


                    auto& controlpoints = controlpointses.back();

                    // remove last comma and add brackets
                    int index = controlpoints.rfind(',');
                    controlpoints.resize(index);

                    controlpoints.insert(0, 1, '[');
                    controlpoints.append(1, ']');
                }

                // With just 3 points provided OCCT gives a quadratic spline where
                // the middle point is NOT a knot. This needs to be treated differently.
                // FIXME: Decide whether to force a knot or not.
                std::vector<bool> isBetweenC0Points(points.size(), false);
                for (size_t i = 1; i < points.size() - 1; ++i) {
                    if (multiplicities[i - 1] >= myDegree && multiplicities[i + 1] >= myDegree) {
                        isBetweenC0Points[i] = true;
                    }
                }

                int currentgeoid = getHighestCurveIndex();

                // TODO: Bypass this for when there are no C0 knots
                // Create B-spline in pieces between C0 knots
                Gui::Command::runCommand(Gui::Command::Gui, "_finalbsp_poles = []");
                Gui::Command::runCommand(Gui::Command::Gui, "_finalbsp_knots = []");
                Gui::Command::runCommand(Gui::Command::Gui, "_finalbsp_mults = []");
                Gui::Command::runCommand(Gui::Command::Gui, "_bsps = []");
                for (auto& controlpoints : controlpointses) {
                    // TODO: variable degrees?
                    QString cmdstr = QStringLiteral(
                                         "_bsps.append(Part.BSplineCurve())\n"
                                         "_bsps[-1].interpolate(%1, PeriodicFlag=%2)\n"
                                         "_bsps[-1].increaseDegree(%3)"
                    )
                                         .arg(QString::fromLatin1(controlpoints.c_str()))
                                         .arg(QString::fromLatin1(periodic ? "True" : "False"))
                                         .arg(myDegree);
                    Gui::Command::runCommand(Gui::Command::Gui, cmdstr.toLatin1());
                    // Adjust internal knots here (raise multiplicity)
                    // How this contributes to the final B-spline
                    if (controlpoints == controlpointses.front()) {
                        Gui::Command::runCommand(
                            Gui::Command::Gui,
                            "_finalbsp_poles.extend(_bsps[-1].getPoles())"
                        );
                        Gui::Command::runCommand(
                            Gui::Command::Gui,
                            "_finalbsp_knots.extend(_bsps[-1].getKnots())"
                        );
                        Gui::Command::runCommand(
                            Gui::Command::Gui,
                            "_finalbsp_mults.extend(_bsps[-1].getMultiplicities())"
                        );
                    }
                    else {
                        Gui::Command::runCommand(
                            Gui::Command::Gui,
                            "_finalbsp_poles.extend(_bsps[-1].getPoles()[1:])"
                        );
                        Gui::Command::runCommand(
                            Gui::Command::Gui,
                            "_finalbsp_knots.extend([_finalbsp_knots[-1] + i "
                            "for i in _bsps[-1].getKnots()[1:]])"
                        );
                        Gui::Command::runCommand(
                            Gui::Command::Gui,
                            "_finalbsp_mults[-1] = 3"
                        );  // FIXME: Hardcoded
                        Gui::Command::runCommand(
                            Gui::Command::Gui,
                            "_finalbsp_mults.extend(_bsps[-1].getMultiplicities()[1:])"
                        );
                    }
                }

                // {"poles", "mults", "knots", "periodic", "degree", "weights", "CheckRational",
                // NULL};
                Gui::cmdAppObjectArgs(
                    sketchgui->getObject(),
                    "addGeometry(Part.BSplineCurve"
                    "(_finalbsp_poles,_finalbsp_mults,_finalbsp_knots,%s,%d,None,False),%s)",
                    periodic ? "True" : "False",
                    myDegree,
                    constructionModeAsBooleanText()
                );
                currentgeoid++;

                // TODO: Confirm we do not need to delete individual elements
                Gui::Command::runCommand(Gui::Command::Gui, "del(_bsps)\n");
                Gui::Command::runCommand(Gui::Command::Gui, "del(_finalbsp_poles)\n");
                Gui::Command::runCommand(Gui::Command::Gui, "del(_finalbsp_knots)\n");
                Gui::Command::runCommand(Gui::Command::Gui, "del(_finalbsp_mults)\n");

                // autoconstraints were added to the knots, which is ok because they must go to the
                // right position, or the user will freak-out if they appear out of the
                // autoconstrained position. However, autoconstraints on the first and last knot, in
                // non-periodic b-splines (with appropriate endpoint knot multiplicity) as the ones
                // created by this tool are intended for the b-spline endpoints, and not for the
                // knots, so here we retrieve any autoconstraint on those knots and mangle it to the
                // endpoint.
                if (!periodic) {
                    for (auto& constr : sketchgui->getSketchObject()->Constraints.getValues()) {
                        if (constr->First == geoIds[0]
                            && constr->FirstPos == Sketcher::PointPos::start) {
                            constr->First = currentgeoid;
                            constr->FirstPos = Sketcher::PointPos::start;
                        }
                        else if (constr->First == geoIds.back()
                                 && constr->FirstPos == Sketcher::PointPos::start) {
                            constr->First = currentgeoid;
                            constr->FirstPos = Sketcher::PointPos::end;
                        }
                    }
                }

                // Constraint knots to B-spline.
                std::stringstream cstream;

                cstream << "conList = []\n";

                int knotNumber = 0;
                for (size_t i = 0; i < geoIds.size(); i++) {
                    if (isBetweenC0Points[i]) {
                        // Constraint point on curve
                        cstream << "conList.append(Sketcher.Constraint('PointOnObject',"
                                << geoIds[0] + i << ","
                                << static_cast<int>(Sketcher::PointPos::start) << ","
                                << currentgeoid << "))\n";
                    }
                    else {
                        cstream << "conList.append(Sketcher.Constraint('InternalAlignment:Sketcher:"
                                   ":BSplineKnotPoint',"
                                << geoIds[0] + i << ","
                                << static_cast<int>(Sketcher::PointPos::start) << ","
                                << currentgeoid << "," << knotNumber << "))\n";
                        // NOTE: Assume here that the spline shape doesn't change on increasing knot
                        // multiplicity.
                        // Change the knot multiplicity here because the user asked and it's not C0
                        // NOTE: The knot number here has to be provided in the OCCT ordering.
                        if (multiplicities[i] > 1 && multiplicities[i] < myDegree) {
                            Gui::cmdAppObjectArgs(
                                sketchgui->getObject(),
                                "modifyBSplineKnotMultiplicity(%d, %d, %d) ",
                                currentgeoid,
                                knotNumber + 1,
                                multiplicities[i] - 1
                            );
                        }
                        knotNumber++;
                    }
                }

                cstream << Gui::Command::getObjectCmd(sketchgui->getObject())
                        << ".addConstraint(conList)\n";
                cstream << "del conList\n";

                Gui::Command::doCommand(Gui::Command::Doc, cstream.str().c_str());

                // for showing the rest of internal geometry on creation
                Gui::cmdAppObjectArgs(sketchgui->getObject(), "exposeInternalGeometry(%d)", currentgeoid);
            }

            Gui::Command::commitCommand();
            draftCommitted = true;
        }
        catch (const Base::Exception&) {
            Gui::NotifyError(
                sketchgui,
                QT_TRANSLATE_NOOP("Notifications", "Error"),
                QT_TRANSLATE_NOOP("Notifications", "Error creating B-spline")
            );
            Gui::Command::abortCommand();

            tryAutoRecomputeIfNotSolve(sketchgui->getSketchObject());

            return;
        }
    }

    void generateAutoConstraints() override
    {
        // The auto constraints are already generated in canGoToNextMode


        // Ensure temporary autoconstraints do not generate a redundancy and that the geometry
        // parameters are accurate This is particularly important for adding widget mandated
        // constraints.
        removeRedundantAutoConstraints();
    }

    void createAutoConstraints() override
    {
        // execute python command to create autoconstraints
        createGeneratedAutoConstraints(true);

        sugConstraints[0].clear();
        sugConstraints[1].clear();
    }

    std::list<Gui::InputHint> getToolHints() const override
    {
        using State = std::pair<ConstructionMethod, SelectMode>;
        using enum Gui::InputHint::UserInput;

        const Gui::InputHint switchModeHint {tr("%1 switch mode"), {KeyM}};
        if (useCreationPanel) {
            if (originalSpline) {
                return {{tr("%1 select or drag a control pole"), {MouseLeft}}};
            }
            return {
                {tr("%1 place, select, or insert a point"), {MouseLeft}},
                {tr("%1 delete the selected point"), {KeyDelete}},
                switchModeHint,
            };
        }

        return Gui::lookupHints<State>(
            {constructionMethod(), state()},
            {
                // ControlPoints method
                {.state = {ConstructionMethod::ControlPoints, SelectMode::SeekFirst},
                 .hints =
                     {
                         {tr("%1 pick first control point"), {MouseLeft}},
                         switchModeHint,
                         {tr("%1 + degree"), {KeyU}},
                         {tr("%1 - degree"), {KeyJ}},
                     }},
                {.state = {ConstructionMethod::ControlPoints, SelectMode::SeekSecond},
                 .hints =
                     {
                         {tr("%1 pick next control point"), {MouseLeft}},
                         {tr("%1 finish B-spline"), {MouseRight}},
                         switchModeHint,
                         {tr("%1 + degree"), {KeyU}},
                         {tr("%1 - degree"), {KeyJ}},
                     }},

                // Knots method
                {.state = {ConstructionMethod::Knots, SelectMode::SeekFirst},
                 .hints =
                     {
                         {tr("%1 pick first knot"), {MouseLeft}},
                         switchModeHint,
                         {tr("%1 toggle periodic"), {KeyR}},
                     }},
                {.state = {ConstructionMethod::Knots, SelectMode::SeekSecond},
                 .hints =
                     {
                         {tr("%1 pick next knot"), {MouseLeft}},
                         {tr("%1 finish B-spline"), {MouseRight}},
                         switchModeHint,
                         {tr("%1 toggle periodic"), {KeyR}},
                     }},
            });
    }

    std::string getToolName() const override
    {
        return useCreationPanel ? "DSH_BSplineCreation"
                                : "DSH_BSpline";
    }

    QString getCrosshairCursorSVGName() const override
    {
        if (constructionMethod() == ConstructionMethod::ControlPoints) {
            if (periodic) {
                return QStringLiteral("Sketcher_Pointer_Create_Periodic_BSpline");
            }
            else {
                return QStringLiteral("Sketcher_Pointer_Create_BSpline");
            }
        }
        else {
            if (periodic) {
                return QStringLiteral("Sketcher_Pointer_Create_Periodic_BSplineByInterpolation");
            }
            else {
                return QStringLiteral("Sketcher_Pointer_Create_BSplineByInterpolation");
            }
        }
    }

    std::unique_ptr<QWidget> createWidget() const override
    {
        if (useCreationPanel) {
            return std::make_unique<BSplineCreationWidget>();
        }
        return std::make_unique<SketcherToolDefaultWidget>();
    }

    bool isWidgetVisible() const override
    {
        return true;
    }

    QPixmap getToolIcon() const override
    {
        return Gui::BitmapFactory().pixmap("Sketcher_CreateBSpline");
    }

    QString getToolWidgetText() const override
    {
        return originalSpline ? tr("Edit B-spline")
                              : useCreationPanel ? tr("Create B-spline") : tr("B-Spline Parameters");
    }

    bool canGoToNextMode() override
    {
        if (useCreationPanel) {
            appendDraftPoint();
            return false;
        }
        Sketcher::PointPos pointPos = constructionMethod() == ConstructionMethod::ControlPoints
            ? Sketcher::PointPos::mid
            : Sketcher::PointPos::start;
        if (state() == SelectMode::SeekFirst) {
            // insert point for pole/knot, defer internal alignment constraining.
            if (!addPos()) {
                return false;
            }

            // add auto constraints on pole/knot
            auto& ac0 = sugConstraints[0];
            generateAutoConstraintsOnElement(ac0, geoIds.back(), pointPos);

            sketchgui->getSketchObject()->solve();
        }
        else if (state() == SelectMode::SeekSecond) {
            // Prevent adding a new point if it's coincident with the last one.
            if (!points.empty()
                && (prevCursorPosition - getLastPoint()).Length() < Precision::Confusion()) {
                return false;
            }

            // We stay in SeekSecond unless the user closed the bspline.
            bool isClosed = false;

            // check if coincident with first pole/knot
            for (auto& ac : sugConstraints.back()) {
                if (ac.Type == Sketcher::Coincident) {
                    if (ac.GeoId == geoIds[0]) {
                        isClosed = true;
                    }
                    else {
                        // The coincidence with first point may be indirect
                        const auto coincidents
                            = sketchgui->getSketchObject()->getAllCoincidentPoints(ac.GeoId, ac.PosId);
                        if (coincidents.find(geoIds[0]) != coincidents.end()) {
                            isClosed = true;
                        }
                    }
                }
            }

            if (isClosed) {
                if (periodic) {  // if periodic we do not need the last pole/knot
                    return true;
                }
            }
            else {
                setAngleSnapping(true, getLastPoint());
                resetSeekSecond = true;
            }

            // insert circle point for pole/knot, defer internal alignment constraining.
            if (!addPos()) {
                return false;
            }

            // add auto constraints on pole/knot
            auto& ac1 = sugConstraints[1];
            generateAutoConstraintsOnElement(ac1, geoIds.back(), pointPos);
            sugConstraintsBackup.push_back(std::move(ac1));
            ac1.clear();

            return isClosed;
        }
        return true;
    }

    void angleSnappingControl() override
    {
        if (state() == SelectMode::SeekSecond && !points.empty()) {
            setAngleSnapping(true, getLastPoint());
        }
        else {
            setAngleSnapping(false);
        }
    }

    void quit() override
    {
        if (useCreationPanel) {
            DrawSketchHandler::quit();
            return;
        }
        // We must see if we need to create a B-spline before cancelling everything

        if (state() == SelectMode::SeekSecond) {
            if (geoIds.size() > 1) {
                // create B-spline from existing poles/knots
                setState(SelectMode::End);
                finish();
            }
            else {
                // We don't want to finish() as that'll create auto-constraints
                handleContinuousMode();
            }
        }
        else {
            DrawSketchHandler::quit();
        }
    }

    void rightButtonOrEsc() override
    {
        quit();
    }

    void onReset() override
    {
        Gui::Command::abortCommand();
        tryAutoRecomputeIfNotSolve(sketchgui->getSketchObject());
        Gui::Command::openCommand(QT_TRANSLATE_NOOP("Command", "Add Sketch B-Spline"));

        SplineDegree = 3;
        geoIds.clear();
        points.clear();
        multiplicities.clear();
        sugConstraintsBackup.clear();

        toolWidgetManager.resetControls();
    }

    void undoLastPoint()
    {
        if (useCreationPanel) {
            removeDraftPoint();
            return;
        }
        // can only delete last pole/knot if it exists
        if (state() != SelectMode::SeekSecond) {
            return;
        }

        // if only first pole/knot exists it's equivalent to canceling current spline
        if (geoIds.size() == 1) {
            // this also exits b-spline creation if continuous mode is off
            quit();
            return;
        }

        // reverse the steps of press/release button
        try {
            // already ensured that CurrentConstraint == EditCurve.size() > 1
            const int delGeoId = geoIds.back();
            const auto& constraints = sketchgui->getSketchObject()->Constraints.getValues();
            for (int i = constraints.size() - 1; i >= 0; --i) {
                if (delGeoId == constraints[i]->First || delGeoId == constraints[i]->Second
                    || delGeoId == constraints[i]->Third) {
                    Gui::cmdAppObjectArgs(sketchgui->getObject(), "delConstraint(%d)", i);
                }
            }

            // Remove pole/knot
            Gui::cmdAppObjectArgs(sketchgui->getObject(), "delGeometry(%d)", delGeoId);

            sketchgui->getSketchObject()->solve();

            geoIds.pop_back();
            points.pop_back();
            multiplicities.pop_back();
            distances.pop_back();

            updateDataAndDrawToPosition(prevCursorPosition);
        }
        catch (const Base::Exception&) {
            Gui::NotifyError(
                sketchgui,
                QT_TRANSLATE_NOOP("Notifications", "Error"),
                QT_TRANSLATE_NOOP("Notifications", "Error deleting last pole/knot")
            );
            // some commands might have already deleted some constraints/geometries but not
            // others
            Gui::Command::abortCommand();

            sketchgui->getSketchObject()->solve();

            return;
        }
    }

private:
    size_t SplineDegree;
    bool periodic;
    Base::Vector2d prevCursorPosition;
    std::vector<Base::Vector2d> points;
    std::vector<int> multiplicities;
    std::vector<int> geoIds;
    std::vector<bool> isBetweenC0Points;
    std::vector<double> distances;
    bool resetSeekSecond;
    const bool useCreationPanel;
    int editIndex = -1;
    bool showPreviousCurve = false;
    std::unique_ptr<Part::GeomBSplineCurve> originalSpline;
    bool initialThroughPoints = false;
    bool editedPoles = false;
    std::unique_ptr<Part::GeomBSplineCurve> poleBaseline;
    bool throughPoints = useCreationPanel && !periodic;
    bool canUseThroughPoints = false;
    inline static bool showTangents = true;
    inline static bool autoAdjustTangents = true;
    QObject deferredActions;
    BSplineThroughPoints::HandleList handles;
    BSplineThroughPoints::StraightSpans straightSpans;
    struct TangentDrag
    {
        bool outgoing;
        BSplineThroughPoints::Handles initial;
    };
    std::optional<TangentDrag> tangentDrag;
    BSplineCreationWidget* creationWidget = nullptr;
    int selectedPoint = -1;
    bool draggingPoint = false;
    bool draftCommitted = false;
    std::vector<std::vector<AutoConstraint>> draftSuggestions;
    enum class Direction { Free, Tangent, Perpendicular };
    std::vector<Direction> directions;

    std::vector<std::vector<AutoConstraint>> sugConstraintsBackup;

    // Original knot index for a saved through point. Inserted anchors have no
    // solver references. Draft splines carry their own per-point suggestions.
    std::vector<int> sourceRows;

    static constexpr const char* anchorKey = "SketcherBSplineThroughPointCount";

    static long savedAnchorCount(const Part::GeomBSplineCurve& spline)
    {
        if (spline.hasExtension(anchorKey)) {
            const auto ext = std::dynamic_pointer_cast<const Part::GeometryIntExtension>(
                spline.getExtension(anchorKey).lock()
            );
            if (ext) {
                return ext->getValue();
            }
        }
        return -1;
    }

    // Zero explicitly identifies the By poles editor, including cubic Beziers.
    void rememberMode(Part::Geometry& curve) const
    {
        curve.setExtension(std::make_unique<Part::GeometryIntExtension>(
            throughPoints ? static_cast<long>(points.size()) : 0L, anchorKey
        ));
    }

    void rememberCreationMode(int index) const
    {
        auto* sketch = sketchgui->getSketchObject();
        std::unique_ptr<Part::Geometry> curve(sketch->getGeometry(index)->clone());
        rememberMode(*curve);
        if (sketch->setGeometry(index, curve.get()) != 0) {
            throw Base::RuntimeError("Cannot store the spline creation mode");
        }
    }

    void readThroughSpline(const Part::GeomBSplineCurve& spline)
    {
        using namespace BSplineThroughPoints;
        auto bezier = std::unique_ptr<Part::GeomBSplineCurve>(
            static_cast<Part::GeomBSplineCurve*>(spline.clone())
        );
        bezier->increaseDegree(3);
        for (int i = 2; i < bezier->countKnots(); ++i) {
            bezier->increaseMultiplicity(i, 3);
        }
        const auto poles = bezier->getPoles();
        points.clear();
        handles.assign((poles.size() + 2) / 3, std::nullopt);
        sourceRows.resize(handles.size());
        std::iota(sourceRows.begin(), sourceRows.end(), 0);
        directions.assign(handles.size(), Direction::Free);
        straightSpans.assign(handles.size() - 1, false);
        auto point = [&](size_t i) { return Point(poles[i].x, poles[i].y); };
        for (size_t i = 0; i < poles.size(); i += 3) {
            const auto anchor = point(i);
            points.push_back(anchor);
            const Point incoming = i > 0 ? point(i - 1) - anchor : Point {};
            const Point outgoing = i + 1 < poles.size() ? point(i + 1) - anchor : Point {};
            auto type = PointType::Smooth;
            if (i > 0 && i + 1 < poles.size()) {
                if (incoming * outgoing >= 0.0
                    || std::abs(incoming.x * outgoing.y - incoming.y * outgoing.x)
                        > Precision::Confusion() * std::max(incoming.Length(), outgoing.Length())) {
                    type = PointType::Corner;
                }
                else if (std::abs(incoming.Length() - outgoing.Length()) > Precision::Confusion()) {
                    type = PointType::Straight;
                }
            }
            handles[i / 3] = Handles {type, incoming, outgoing};
            if (i + 3 < poles.size()) {
                const auto third = (point(i + 3) - anchor) / 3.0;
                straightSpans[i / 3] = (point(i + 1) - anchor - third).Length() < Precision::Confusion()
                    && (point(i + 2) - anchor - 2.0 * third).Length() < Precision::Confusion();
            }
        }
        throughPoints = true;
    }

    // Snap references follow the draft point, not the row it happens to occupy.
    const AutoConstraint* attachment(size_t i) const
    {
        if (originalSpline || i >= draftSuggestions.size()) {
            return nullptr;
        }
        for (const auto& hint : draftSuggestions[i]) {
            if (hint.Type == Sketcher::Coincident || hint.Type == Sketcher::PointOnObject
                || hint.Type == Sketcher::Symmetric) {
                return &hint;
            }
        }
        return nullptr;
    }

    const Part::GeomCurve* directionTarget(size_t i) const
    {
        const auto* link = attachment(i);
        if (!link || link->PosId == Sketcher::PointPos::mid) {
            return nullptr;
        }
        return dynamic_cast<const Part::GeomCurve*>(sketchgui->getSketchObject()->getGeometry(link->GeoId));
    }

    // Each through point is a full-multiplicity cubic join. Its adjacent
    // control vectors are the two one-sided derivatives, up to scale.
    void alignDraftDirections()
    {
        using namespace BSplineThroughPoints;
        if (!throughPoints || originalSpline) {
            return;
        }
        for (size_t i = 0; i < points.size(); ++i) {
            const auto* link = attachment(i);
            if (!link) {
                continue;
            }
            const auto* curve = directionTarget(i);
            double u = 0;
            if (link->Type == Sketcher::Coincident) {
                const auto p = sketchgui->getSketchObject()->getPoint(link->GeoId, link->PosId);
                points[i] = Point(p.x, p.y);
            }
            // An axis snap fixes just one coordinate. Keep the other at the pick.
            else if (link->GeoId == Sketcher::GeoEnum::VAxis) {
                points[i].x = 0;
            }
            else if (link->GeoId == Sketcher::GeoEnum::HAxis) {
                points[i].y = 0;
            }
            else if (curve && curve->closestParameter(Base::Vector3d(points[i].x, points[i].y, 0), u)) {
                const auto p = curve->pointAtParameter(u);
                points[i] = Point(p.x, p.y);
            }
            if (directions[i] == Direction::Free || !curve || points.size() < 2) {
                continue;
            }
            Base::Vector3d tangent;
            if (!curve->closestParameter(Base::Vector3d(points[i].x, points[i].y, 0), u)
                || !curve->tangent(u, tangent)) {
                continue;
            }
            const Point axis = directions[i] == Direction::Tangent
                ? Point(tangent.x, tangent.y) : Point(-tangent.y, tangent.x);
            auto pair = handlesAt(points, handles, i);
            auto orient = [&](Point& v) {
                v = withLength(axis, (v * axis < 0 ? -1.0 : 1.0) * v.Length());
            };
            orient(pair.outgoing);
            orient(pair.incoming);
            handles[i] = pair;
        }
    }

    void refreshDirection(BSplineCreationWidget* widget)
    {
        widget->directionRow->setVisible(throughPoints && !originalSpline);
        if (!throughPoints || originalSpline) {
            return;
        }
        auto* options = widget->direction;
        const QSignalBlocker block(options);
        options->clear();
        options->addItem(tr("Free"), int(Direction::Free));
        const auto* target = selectedPoint < 0 ? nullptr : directionTarget(selectedPoint);
        const bool straight = selectedPoint >= 0
            && (BSplineThroughPoints::isStraight(straightSpans, selectedPoint - 1)
                || BSplineThroughPoints::isStraight(straightSpans, selectedPoint));
        options->setEnabled(target && !straight);
        options->setToolTip(straight ? tr("Make adjacent segments curved to set a direction.")
                                     : QString());
        if (!target) {
            options->setToolTip(tr("Place a through point on an edge to constrain its direction."));
            return;
        }
        options->setToolTip(QString());
        const int id = attachment(selectedPoint)->GeoId;
        const auto edge = id == -1 ? tr("horizontal axis") : id == -2 ? tr("vertical axis")
            : id < 0 ? tr("External edge %1").arg(-id - 2) : tr("Edge %1").arg(id + 1);
        options->addItem(tr("Tangent to %1").arg(edge), int(Direction::Tangent));
        options->addItem(tr("Perpendicular to %1").arg(edge), int(Direction::Perpendicular));
        options->setCurrentIndex(options->findData(int(directions[selectedPoint])));
    }

    void changeMode(bool through)
    {
        if (through == throughPoints || (through && periodic)
            || (originalSpline && (ShapeGeometry.empty() || orderChanged()))) {
            redrawDraft(false);
            return;
        }
        if (originalSpline) {
            const auto& current = static_cast<const Part::GeomBSplineCurve&>(*ShapeGeometry.front());
            if (through) {
                readThroughSpline(current);
            }
            else {
                poleBaseline.reset(static_cast<Part::GeomBSplineCurve*>(current.clone()));
                points.clear();
                for (const auto& p : current.getPoles()) {
                    points.emplace_back(p.x, p.y);
                }
            }
        }
        throughPoints = through;
        selectedPoint = -1;
        resizeThroughData();
        redrawDraft();
    }

    void moveTangent(const Base::Vector2d& pos)
    {
        using namespace BSplineThroughPoints;
        const auto index = static_cast<size_t>(selectedPoint);
        const auto offset = pos - points[index];
        if (offset.Length() < pointPickTolerance() / 3.0) {
            return;
        }
        const bool lineJoin = (index > 0 && isStraight(straightSpans, index - 1))
            || isStraight(straightSpans, index);
        handles[index] = dragHandle(tangentDrag->initial, tangentDrag->outgoing, offset, lineJoin);
        editedPoles = true;
        redrawDraft(false);
    }

    void restoreCurvature(size_t index)
    {
        using namespace BSplineThroughPoints;
        const auto chord = points[index + 1] - points[index];
        auto start = handlesAt(points, handles, index);
        auto end = handlesAt(points, handles, index + 1);
        const auto onLine = [&](Point offset) {
            return std::abs(offset.x * chord.y - offset.y * chord.x)
                <= Precision::Confusion() * chord.Length();
        };
        // Reopened straight spans have lost their original off-line handles.
        // Retain the neighboring spans and restore a draggable arc even for two points.
        if (onLine(start.outgoing) && onLine(end.incoming)) {
            const Point lift(-chord.y / 6.0, chord.x / 6.0);
            start.outgoing = chord / 3.0 + lift;
            end.incoming = lift - chord / 3.0;
            start.type = end.type = PointType::Corner;
            handles[index] = start;
            handles[index + 1] = end;
        }
    }

    void setPointType(BSplineThroughPoints::PointType type)
    {
        using namespace BSplineThroughPoints;
        if (selectedPoint <= 0 || selectedPoint + 1 >= static_cast<int>(points.size())) {
            return;
        }
        auto value = effectiveHandles(points, handles, straightSpans, selectedPoint);
        value.type = type;
        if (type == PointType::Smooth) {
            value.incoming = -value.outgoing;
        }
        else if (type == PointType::Straight) {
            value.incoming = withLength(-value.outgoing, value.incoming.Length());
        }
        handles[selectedPoint] = value;
        editedPoles = true;
        QTimer::singleShot(0, &deferredActions, [this] { redrawDraft(false); });
    }

    template<class Visit>
    void visitGrips(Visit visit) const
    {
        using namespace BSplineThroughPoints;
        if (!throughPoints || !showTangents || points.size() < 2) {
            return;
        }
        for (size_t i = 0; i < points.size(); ++i) {
            const auto pair = effectiveHandles(points, handles, straightSpans, i);
            if (i && !isStraight(straightSpans, i - 1)
                && pair.incoming.Length() > Precision::Confusion()) {
                visit(i, points[i] + pair.incoming, false);
            }
            if (i + 1 < points.size() && !isStraight(straightSpans, i)
                && pair.outgoing.Length() > Precision::Confusion()) {
                visit(i, points[i] + pair.outgoing, true);
            }
        }
    }

    struct ControlHit {
        int row = -1;
        std::optional<bool> outgoing;
    };

    ControlHit pickControl(const Base::Vector2d& pos) const
    {
        ControlHit hit;
        double best = pointPickTolerance() * 1.8;
        for (size_t i = 0; i < points.size(); ++i) {
            const double distance = (points[i] - pos).Length();
            if (distance < best) {
                best = distance;
                hit.row = static_cast<int>(i);
            }
        }
        visitGrips([&](size_t i, const auto& tip, bool outgoing) {
            const double distance = (tip - pos).Length();
            if (distance < best && distance < pointPickTolerance() * 1.5) {
                best = distance;
                hit = {static_cast<int>(i), outgoing};
            }
        });
        return hit;
    }

    void pressRightButton(Base::Vector2d pos) override
    {
        if (useCreationPanel && throughPoints && points.size() > 1 && !ShapeGeometry.empty()) {
            using namespace BSplineThroughPoints;
            const auto hit = pickControl(pos);
            if (hit.row >= 0) {
                selectedPoint = hit.row;
                redrawDraft();
                if (hit.outgoing || hit.row == 0 || hit.row + 1 == static_cast<int>(points.size())) {
                    return;
                }
                const bool before = isStraight(straightSpans, hit.row - 1);
                const bool after = isStraight(straightSpans, hit.row);
                const auto type = effectiveHandles(points, handles, straightSpans, hit.row).type;
                QMenu menu;
                menu.setObjectName(QStringLiteral("BSplinePointMenu"));
                auto addType = [&](QString label, PointType choice, bool enabled) {
                    auto* action = menu.addAction(label);
                    action->setCheckable(true);
                    action->setChecked(type == choice);
                    action->setEnabled(enabled);
                    action->setData(int(choice));
                };
                addType(tr("Smooth"), PointType::Smooth, !before && !after);
                addType(tr("Straight"), PointType::Straight, !(before && after));
                addType(tr("Corner"), PointType::Corner, true);
                QPointer<QObject> guard(&deferredActions);
                if (auto* action = menu.exec(QCursor::pos()); guard && action) {
                    setPointType(static_cast<PointType>(action->data().toInt()));
                }
                return;
            }
            const auto insertion = insertionOnCurve(pos, pointPickTolerance());
            if (insertion) {
                const auto index = static_cast<size_t>(insertion->first - 1);
                QMenu menu;
                auto* action = menu.addAction(straightSpans[index] ? tr("Make Segment Curved")
                                                                : tr("Make Segment Straight"));
                if (directions[index] != Direction::Free || directions[index + 1] != Direction::Free) {
                    action->setEnabled(false);
                    action->setText(tr("Set both point directions to Free to straighten"));
                }
                if (menu.exec(QCursor::pos()) == action) {
                    straightSpans[index] = !straightSpans[index];
                    if (!straightSpans[index]) {
                        restoreCurvature(index);
                    }
                    editedPoles = true;
                    redrawDraft();
                }
                return;
            }
        }
        DrawSketchHandlerBSplineBase::pressRightButton(pos);
    }

    void resizeThroughData()
    {
        directions.resize(points.size(), Direction::Free);
        handles.resize(points.size());
        straightSpans.resize(points.empty() ? 0 : points.size() - 1);
    }

    void onWidgetChanged() override
    {
        if (useCreationPanel) {
            creationWidget = static_cast<BSplineCreationWidget*>(toolwidget);
        }
        DrawSketchHandlerBSplineBase::onWidgetChanged();
        if (!creationWidget) {
            return;
        }
        auto* widget = creationWidget;
        widget->setComboboxVisible(0, false);
        widget->showPrevious->setVisible(bool(originalSpline));
        if (originalSpline) {
            widget->modeGroup->button(1)->setEnabled(canUseThroughPoints);
            widget->done->setText(tr("Apply"));
            widget->showPrevious->setChecked(showPreviousCurve);
            QObject::connect(widget->showPrevious, &QCheckBox::toggled, widget, [this](bool checked) {
                showPreviousCurve = checked;
                sketchgui->setPatternPreviewHidden(checked ? std::set<int>{} : std::set<int>{editIndex}, {});
                redrawDraft(false);
            });
        }
        widget->showHandles->setChecked(showTangents);
        widget->autoTangents->setChecked(autoAdjustTangents);
        QObject::connect(widget->modeGroup, &QButtonGroup::idClicked, widget, [this](int mode) {
            changeMode(mode == 1);
        });
        QObject::connect(widget->showHandles, &QCheckBox::toggled, widget, [this](bool checked) {
            showTangents = checked;
            redrawDraft(false);
        });
        QObject::connect(widget->autoTangents, &QCheckBox::toggled, widget, [](bool checked) {
            autoAdjustTangents = checked;
        });
        QObject::connect(widget->pointType, &QComboBox::activated, widget, [this, widget](int row) {
            setPointType(static_cast<BSplineThroughPoints::PointType>(
                widget->pointType->itemData(row).toInt()));
        });
        QObject::connect(widget->points, &QListWidget::currentRowChanged, widget, [this](int row) {
            selectedPoint = row;
            redrawDraft(false);
        });
        QObject::connect(widget->direction, &QComboBox::activated, widget, [this, widget](int row) {
            if (selectedPoint >= 0 && selectedPoint < static_cast<int>(directions.size())) {
                directions[selectedPoint] = static_cast<Direction>(widget->direction->itemData(row).toInt());
                redrawDraft();
            }
        });
        QObject::connect(widget->up, &QPushButton::clicked, widget, [this] {
            moveRow(selectedPoint, selectedPoint - 1);
        });
        QObject::connect(widget->down, &QPushButton::clicked, widget, [this] {
            moveRow(selectedPoint, selectedPoint + 1);
        });
        QObject::connect(widget->points->model(), &QAbstractItemModel::rowsMoved, widget,
                         [this](const QModelIndex&, int first, int, const QModelIndex&, int destination) {
            // Qt reports the insertion boundary before removing the source row.
            moveRow(first, destination > first ? destination - 1 : destination);
        });
        QObject::connect(widget->remove, &QPushButton::clicked, widget, [this] {
            removeDraftPoint();
        });
        QObject::connect(widget->done, &QPushButton::clicked, widget, [this] { finishDraft(); });
        QObject::connect(widget->cancel, &QPushButton::clicked, widget, [this] { quit(); });
        redrawDraft();
    }

    void mouseMove(SnapManager::SnapHandle snapHandle) override
    {
        if (useCreationPanel) {
            updateDataAndDrawToPosition(snapHandle.cursorPos);
            return;
        }
        DrawSketchHandlerBSplineBase::mouseMove(std::move(snapHandle));
    }

    bool pressButton(Base::Vector2d pos) override
    {
        if (!useCreationPanel) {
            return DrawSketchHandlerBSplineBase::pressButton(pos);
        }
        updateDataAndDrawToPosition(pos);
        onButtonPressed(pos);
        return true;
    }

    void onButtonPressed(Base::Vector2d pos) override
    {
        if (!useCreationPanel) {
            DrawSketchHandlerBSplineBase::onButtonPressed(pos);
            return;
        }
        const double tolerance = pointPickTolerance();
        const auto hit = pickControl(pos);
        if (hit.row >= 0) {
            selectedPoint = hit.row;
            if (hit.outgoing) {
                tangentDrag = TangentDrag {*hit.outgoing, BSplineThroughPoints::effectiveHandles(
                    points, handles, straightSpans, selectedPoint)};
            }
            else {
                draggingPoint = true;
            }
            redrawDraft();
        }
        else if (const auto insertion = insertionOnCurve(pos, tolerance);
                 insertion && (throughPoints || !originalSpline)) {
            const auto& [index, position] = *insertion;
            insertDraftPoint(index, position);
        }
        else if (originalSpline && points.size() >= 2) {
            selectedPoint = -1;
            redrawDraft();
        }
        else {
            appendDraftPoint();
        }
    }

    void insertDraftPoint(int index, const Base::Vector2d& position)
    {
        if (throughPoints) {
            const bool wasStraight = straightSpans[index - 1];
            straightSpans.insert(straightSpans.begin() + index, wasStraight);
            if (originalSpline) {
                sourceRows.insert(sourceRows.begin() + index, -1);
            }
        }
        handles.insert(handles.begin() + index, std::nullopt);
        directions.insert(directions.begin() + index, Direction::Free);
        distances.resize(points.size(), -1);
        points.insert(points.begin() + index, position);
        if (!originalSpline) {
            multiplicities.insert(multiplicities.begin() + index, 1);
            std::vector<AutoConstraint> suggestions;
            seekAutoConstraint(suggestions, position, Base::Vector2d());
            draftSuggestions.insert(draftSuggestions.begin() + index, std::move(suggestions));
        }
        distances.insert(distances.begin() + index, -1);
        distances[index + 1] = -1;
        selectedPoint = index;
        editedPoles = true;
        redrawDraft();
    }

    bool releaseButton(Base::Vector2d pos) override
    {
        if (!useCreationPanel) {
            return DrawSketchHandlerBSplineBase::releaseButton(pos);
        }
        if (draggingPoint) {
            moveDraftPoint(pos);
            draggingPoint = false;
        }
        if (tangentDrag) {
            moveTangent(pos);
            tangentDrag.reset();
        }
        return true;
    }

    void registerPressedKey(bool pressed, int key) override
    {
        if (useCreationPanel) {
            if (key == SoKeyboardEvent::KEY_DELETE || key == SoKeyboardEvent::PAD_DELETE) {
                if (!pressed) {
                    removeDraftPoint();
                }
                return;
            }
            if (key == SoKeyboardEvent::RETURN && !pressed && points.size() > 1) {
                finishDraft();
                return;
            }
            if (originalSpline) {
                DrawSketchHandler::registerPressedKey(pressed, key);
                return;
            }
        }
        DrawSketchHandlerBSplineBase::registerPressedKey(pressed, key);
    }

    double pointPickTolerance() const
    {
        return .18 * sketchgui->getScaleFactor();
    }

    void appendDraftPoint()
    {
        if (!points.empty() && (prevCursorPosition - points.back()).Length() < Precision::Confusion()) {
            return;
        }
        const bool first = points.empty();
        points.push_back(prevCursorPosition);
        resizeThroughData();
        if (originalSpline) {
            sourceRows.push_back(-1);
            editedPoles = true;
        }
        else {
            multiplicities.push_back(1);
            draftSuggestions.push_back(sugConstraints[first ? 0 : 1]);
        }
        distances.resize(points.size(), -1);
        selectedPoint = static_cast<int>(points.size()) - 1;
        redrawDraft();
    }

    std::optional<std::pair<int, Base::Vector2d>> insertionOnCurve(Base::Vector2d pos, double tol) const
    {
        if (ShapeGeometry.empty()) {
            return std::nullopt;
        }
        const auto* spline = static_cast<const Part::GeomBSplineCurve*>(ShapeGeometry.front().get());
        // Hit-test a polyline approximation. The analytic projector can fall back to an
        // end parameter for straight or nearly straight draft splines.
        const double first = spline->getFirstParameter();
        const double last = spline->getLastParameter();
        const int samples = std::clamp(static_cast<int>(points.size()) * 16, 80, 512);
        const double step = (last - first) / samples;
        const auto start = spline->pointAtParameter(first);
        Base::Vector2d previous(start.x, start.y);
        double best = tol;
        std::optional<double> hit;
        for (int i = 1; i <= samples; ++i) {
            const auto value = spline->pointAtParameter(first + i * step);
            const Base::Vector2d current(value.x, value.y);
            const auto segment = current - previous;
            const double squaredLength = segment * segment;
            if (squaredLength > 0.) {
                const double along = std::clamp(((pos - previous) * segment) / squaredLength, 0., 1.);
                const double separation = (pos - previous - along * segment).Length();
                if (separation < best) {
                    best = separation;
                    hit = first + (i - 1 + along) * step;
                }
            }
            previous = current;
        }
        if (!hit) {
            return std::nullopt;
        }
        const double parameter = *hit;
        const auto onCurve = spline->pointAtParameter(parameter);
        const Base::Vector2d projected(onCurve.x, onCurve.y);
        if ((projected - pos).Length() > tol
            || (projected - points.front()).Length() < Precision::Confusion()
            || (projected - points.back()).Length() < Precision::Confusion()) {
            return std::nullopt;
        }

        int index = 1;
        const auto knots = spline->getKnots();
        if ((throughPoints || constructionMethod() == ConstructionMethod::Knots)
            && knots.size() == points.size()) {
            index = static_cast<int>(std::upper_bound(knots.begin(), knots.end(), parameter) - knots.begin());
        }
        else if (constructionMethod() == ConstructionMethod::ControlPoints && !periodic) {
            const auto mults = spline->getMultiplicities();
            std::vector<double> expandedKnots;
            for (size_t i = 0; i < knots.size(); ++i) {
                expandedKnots.insert(expandedKnots.end(), mults[i], knots[i]);
            }
            const int degree = spline->getDegree();
            // Greville abscissae map the curve pick to its neighbors in the control polygon.
            for (; index < static_cast<int>(points.size()) - 1; ++index) {
                const auto start = expandedKnots.begin() + index + 1;
                if (parameter < std::accumulate(start, start + degree, 0.0) / degree) {
                    break;
                }
            }
        }
        else {
            index += static_cast<int>((parameter - first) / (last - first) * (points.size() - 1));
        }
        return std::pair {
            std::clamp(index, 1, static_cast<int>(points.size()) - 1), projected
        };
    }

    void moveDraftPoint(Base::Vector2d pos)
    {
        int index = selectedPoint;
        if (index < 0 || (points[index] - pos).Length() < Precision::Confusion()) {
            return;
        }
        if (throughPoints && !originalSpline) {
            const auto* previous = attachment(index);
            const int oldId = previous ? previous->GeoId : Sketcher::GeoEnum::GeoUndef;
            seekAutoConstraint(draftSuggestions[index], pos, Base::Vector2d());
            if (!directionTarget(index) || attachment(index)->GeoId != oldId) {
                directions[index] = Direction::Free;
            }
        }
        const auto motion = pos - points[index];
        if (throughPoints) {
            using namespace BSplineThroughPoints;
            const auto previous = points;
            if (!autoAdjustTangents) {
                for (int i = std::max(0, index - 1);
                     i <= std::min(index + 1, static_cast<int>(points.size()) - 1); ++i) {
                    if (!handles[i]) {
                        handles[i] = defaultHandles(points, i);
                    }
                }
            }
            points[index] = pos;
            if (autoAdjustTangents) {
                const auto last = static_cast<int>(points.size()) - 1;
                for (int i = std::max(0, index - 1); i <= std::min(index + 1, last); ++i) {
                    if (!handles[i]) {
                        continue;
                    }
                    const auto left = std::max(0, i - 1);
                    const auto right = std::min(last, i + 1);
                    const auto before = previous[right] - previous[left];
                    const auto after = points[right] - points[left];
                    if (before.Length() > Precision::Confusion()
                        && after.Length() > Precision::Confusion()) {
                        const auto angle = std::atan2(after.y, after.x) - std::atan2(before.y, before.x);
                        const auto scale = after.Length() / before.Length();
                        handles[i]->incoming.Rotate(angle).Scale(scale);
                        handles[i]->outgoing.Rotate(angle).Scale(scale);
                    }
                }
            }
            const auto axis = points.back() - points.front();
            auto swapPoints = [&](int next) {
                std::swap(points[index], points[next]);
                std::swap(handles[index], handles[next]);
                std::swap(directions[index], directions[next]);
                if (originalSpline) {
                    std::swap(sourceRows[index], sourceRows[next]);
                }
                if (!originalSpline) {
                    std::swap(draftSuggestions[index], draftSuggestions[next]);
                }
                for (int span = std::max(0, std::min(index, next) - 1);
                     span <= std::min(static_cast<int>(straightSpans.size()) - 1, std::max(index, next));
                     ++span) {
                    straightSpans[span] = false;
                }
                index = next;
            };
            while (index > 1 && (pos - points[index - 1]) * axis < 0.0) {
                swapPoints(index - 1);
            }
            while (index > 0 && index + 2 < static_cast<int>(points.size())
                   && (pos - points[index + 1]) * axis > 0.0) {
                swapPoints(index + 1);
            }
            selectedPoint = index;
            editedPoles = true;
            redrawDraft();
            return;
        }
        points[index] = pos;
        if (originalSpline) {
            editedPoles = true;
            redrawDraft();
            return;
        }
        draftSuggestions[index].clear();
        distances.resize(points.size(), -1);
        auto swapNeighbors = [&](int neighbor) {
            std::swap(points[index], points[neighbor]);
            std::swap(multiplicities[index], multiplicities[neighbor]);
            std::swap(draftSuggestions[index], draftSuggestions[neighbor]);
            distances[index] = -1;
            if (index + 1 < static_cast<int>(points.size())) {
                distances[index + 1] = -1;
            }
            index = neighbor;
        };
        while (index > 1) {
            const auto axis = points[index - 1] - points[index - 2];
            if (motion * axis >= 0 || (pos - points[index - 1]) * axis >= 0) {
                break;
            }
            swapNeighbors(index - 1);
        }
        while (index > 0 && index + 2 < static_cast<int>(points.size())) {
            const auto axis = points[index + 2] - points[index + 1];
            if (motion * axis <= 0 || (pos - points[index + 1]) * axis <= 0) {
                break;
            }
            swapNeighbors(index + 1);
        }
        distances[index] = -1;
        if (index + 1 < static_cast<int>(points.size())) {
            distances[index + 1] = -1;
        }
        selectedPoint = index;
        redrawDraft();
    }

    bool orderChanged() const
    {
        if (!originalSpline || !throughPoints) {
            return false;
        }
        if (sourceRows.size() != static_cast<size_t>(originalSpline->countKnots())) {
            return true;
        }
        for (size_t row = 0; row < sourceRows.size(); ++row) {
            if (sourceRows[row] != static_cast<int>(row)) {
                return true;
            }
        }
        return false;
    }

    bool canChangeOrder() const
    {
        return !originalSpline || throughPoints;
    }

    void moveRow(int from, int to)
    {
        const int count = static_cast<int>(points.size());
        if (!canChangeOrder() || from < 0 || from >= count || to < 0 || to >= count || from == to) {
            return;
        }
        const int first = std::min(from, to);
        const int last = std::max(from, to);
        auto move = [=](auto& data) {
            std::rotate(data.begin() + first, data.begin() + (from < to ? first + 1 : last),
                        data.begin() + last + 1);
        };
        move(points);
        move(handles);
        move(directions);
        if (originalSpline) {
            move(sourceRows);
        }
        if (!originalSpline) {
            move(multiplicities);
            move(draftSuggestions);
        }
        // A straight segment belongs to an adjacent pair, not to a list row.
        // Keep the spans inside the shifted block and clear only broken joins.
        if (throughPoints) {
            if (from < to) {
                std::rotate(straightSpans.begin() + first, straightSpans.begin() + first + 1,
                            straightSpans.begin() + last);
            }
            else {
                std::rotate(straightSpans.begin() + first, straightSpans.begin() + last - 1,
                            straightSpans.begin() + last);
            }
            straightSpans[from < to ? last - 1 : first] = false;
            if (first > 0) {
                straightSpans[first - 1] = false;
            }
            if (last < count - 1) {
                straightSpans[last] = false;
            }
        }
        distances.assign(points.size(), -1);
        selectedPoint = to;
        editedPoles = true;
        redrawDraft();
        creationWidget->points->scrollToItem(creationWidget->points->currentItem());
    }

    void removeDraftPoint()
    {
        if (!canChangeOrder() || selectedPoint < 0 || selectedPoint >= static_cast<int>(points.size())) {
            return;
        }
        if (!straightSpans.empty()) {
            const int span = std::min(selectedPoint, static_cast<int>(straightSpans.size()) - 1);
            if (selectedPoint > 0 && selectedPoint < static_cast<int>(straightSpans.size())) {
                straightSpans[selectedPoint - 1] = false;
            }
            straightSpans.erase(straightSpans.begin() + span);
        }
        if (originalSpline) {
            sourceRows.erase(sourceRows.begin() + selectedPoint);
        }
        points.erase(points.begin() + selectedPoint);
        handles.erase(handles.begin() + selectedPoint);
        directions.erase(directions.begin() + selectedPoint);
        if (!originalSpline) {
            multiplicities.erase(multiplicities.begin() + selectedPoint);
            draftSuggestions.erase(draftSuggestions.begin() + selectedPoint);
        }
        distances.assign(points.size(), -1);
        selectedPoint = std::min(selectedPoint, static_cast<int>(points.size()) - 1);
        draggingPoint = false;
        tangentDrag.reset();
        editedPoles = true;
        redrawDraft();
    }

    void drawDraft()
    {
        try {
            alignDraftDirections();
            createShape(false);
        }
        catch (const Standard_Failure&) {
            ShapeGeometry.clear();
        }
        catch (const Base::Exception&) {
            ShapeGeometry.clear();
        }
        std::list<std::vector<Base::Vector2d>> curves;
        if (!ShapeGeometry.empty()) {
            static CurveConverter converter;
            curves.push_back(converter.toVector2D(ShapeGeometry.front().get()));
        }
        std::vector<Base::Vector2d> guides;
        visitGrips([&](size_t i, const auto& tip, bool) {
            guides.push_back(points[i]);
            guides.push_back(tip);
        });
        if (!throughPoints) {
            for (size_t i = 1; i < points.size(); ++i) {
                guides.push_back(points[i - 1]);
                guides.push_back(points[i]);
            }
        }
        drawEdit(curves);
        drawEditMarkers(points);
        highlightSplineDraft(selectedPoint, guides);
    }

    void redrawDraft(bool updateList = true)
    {
        drawDraft();
        if (!creationWidget) {
            return;
        }
        auto* widget = creationWidget;
        const bool byPoles = !throughPoints;
        if (updateList) {
            const QSignalBlocker blocker(widget->points);
            while (widget->points->count() > static_cast<int>(points.size())) {
                delete widget->points->takeItem(widget->points->count() - 1);
            }
            for (size_t i = 0; i < points.size(); ++i) {
                auto* item = widget->points->item(static_cast<int>(i));
                if (!item) {
                    item = new QListWidgetItem(widget->points);
                }
                QString label = (byPoles ? tr("Pole %1") : tr("Point %1")).arg(i + 1);
                if (i == 0) {
                    label += tr(" · Start");
                }
                else if (i + 1 == points.size()) {
                    label += tr(" · End");
                }
                if (const auto* link = attachment(i)) {
                    label += link->Type == Sketcher::Coincident ? tr("   ·   Coincident")
                                                                : tr("   ·   Point on object");
                    if (throughPoints && directions[i] != Direction::Free) {
                        label += directions[i] == Direction::Tangent ? tr("   ·   Tangent")
                                                                     : tr("   ·   Perpendicular");
                    }
                }
                item->setText(label);
            }
            widget->points->setCurrentRow(selectedPoint, QItemSelectionModel::ClearAndSelect);
        }
        widget->modeGroup->button(byPoles ? 0 : 1)->setChecked(true);
        widget->modeGroup->button(0)->setEnabled(!orderChanged());
        widget->modeGroup->button(1)->setEnabled(originalSpline ? canUseThroughPoints : !periodic);
        const bool selected = canChangeOrder() && selectedPoint >= 0
            && selectedPoint < static_cast<int>(points.size());
        widget->reorderable = canChangeOrder();
        widget->up->setEnabled(selected && selectedPoint > 0);
        widget->down->setEnabled(selected && selectedPoint + 1 < static_cast<int>(points.size()));
        widget->remove->setEnabled(selected);
        refreshDirection(widget);
        widget->showHandles->setEnabled(throughPoints);
        widget->autoTangents->setEnabled(throughPoints);
        widget->setParameterVisible(0, !throughPoints && !originalSpline);
        {
            using namespace BSplineThroughPoints;
            const QSignalBlocker blocker(widget->pointType);
            widget->pointType->clear();
            widget->pointType->setVisible(throughPoints);
            const bool interior = throughPoints && selectedPoint > 0
                && selectedPoint + 1 < static_cast<int>(points.size());
            if (interior) {
                const bool before = isStraight(straightSpans, selectedPoint - 1);
                const bool after = isStraight(straightSpans, selectedPoint);
                if (!before && !after) {
                    widget->pointType->addItem(tr("Smooth Point"), int(PointType::Smooth));
                }
                if (!(before && after)) {
                    widget->pointType->addItem(before || after ? tr("Smooth/Straight Point")
                                                              : tr("Straight Point"),
                                               int(PointType::Straight));
                }
                widget->pointType->addItem(tr("Corner Point"), int(PointType::Corner));
                const auto type = effectiveHandles(points, handles, straightSpans, selectedPoint).type;
                widget->pointType->setCurrentIndex(widget->pointType->findData(int(type)));
                widget->pointType->setEnabled(!(before && after));
            }
            else {
                widget->pointType->addItem(tr("Select an interior point"));
                widget->pointType->setEnabled(false);
            }
        }
        widget->done->setEnabled(points.size() >= 2 && !ShapeGeometry.empty());
        if (points.size() < 2) {
            widget->setNoticeText(points.empty() ? tr("Click in the sketch to place the first point.")
                                                 : tr("Add one more point to finish the spline."));
        }
        else if (throughPoints) {
            widget->setNoticeText(tr("Drag points or their tangent handles. Right-click between "
                                     "points to straighten or curve a segment."));
        }
        else if (originalSpline) {
            widget->setNoticeText(
                tr("Drag a control pole to reshape this spline. Existing constraints remain in effect.")
            );
        }
        else {
            widget->setNoticeText(ShapeGeometry.empty()
                ? tr("The spline could not be constructed. Separate overlapping points or adjust their order.")
                : tr("Click the curve to insert a point. Drag points to reshape or reorder them."));
        }
    }

    int addPoleReference(int curveId, int pole, const Base::Vector3d& p, std::ostringstream& commands)
    {
        const int id = getHighestCurveIndex() + 1;
        Gui::cmdAppObjectArgs(
            sketchgui->getObject(),
            "addGeometry(Part.Circle(App.Vector(%.17g,%.17g,0),App.Vector(0,0,1),1),True)",
            p.x, p.y
        );
        commands << "Sketcher.Constraint('InternalAlignment:Sketcher::BSplineControlPoint',"
                 << id << ",3," << curveId << "," << pole << "),"
                 << "Sketcher.Constraint('Weight'," << id << ",1.0),";
        return id;
    }

    // In this piecewise cubic the through point at join i is pole 3*i.
    // A knot marker only displays the evaluated curve, so it cannot drive
    // the solver. Use internal alignment for just the poles we need.
    void constrainThroughPoints(int curveId)
    {
        using namespace Sketcher;
        const auto* sketch = sketchgui->getSketchObject();
        const auto* spline = sketch->getGeometry<Part::GeomBSplineCurve>(curveId);
        const auto poles = spline->getPoles();
        const int lastPole = static_cast<int>(poles.size()) - 1;
        std::vector<int> helpers(poles.size(), GeoEnum::GeoUndef);
        auto* object = sketchgui->getObject();
        std::ostringstream commands;
        auto reference = [&](int pole) -> std::pair<int, PointPos> {
            if (pole == 0 || pole == lastPole) {
                return {curveId, pole == 0 ? PointPos::start : PointPos::end};
            }
            auto& id = helpers.at(pole);
            if (id == GeoEnum::GeoUndef) {
                id = addPoleReference(curveId, pole, poles.at(pole), commands);
            }
            return {id, PointPos::mid};
        };

        for (size_t i = 0; i < points.size(); ++i) {
            const auto* target = attachment(i);
            if (!target) {
                continue;
            }
            const int pole = static_cast<int>(i) * 3;
            const auto [id, pos] = reference(pole);
            if (target->Type == Coincident) {
                commands << "Sketcher.Constraint('Coincident'," << id << "," << int(pos)
                         << "," << target->GeoId << "," << int(target->PosId) << "),";
            }
            else {
                commands << "Sketcher.Constraint('PointOnObject'," << id << "," << int(pos)
                         << "," << target->GeoId << "),";
            }

            if (directions[i] == Direction::Free) {
                continue;
            }
            const auto* edge = directionTarget(i);
            if (!edge) {
                throw Base::RuntimeError("Missing spline alignment target");
            }
            // Each construction segment is a live derivative, not a frozen angle.
            // Use both sides of an interior join so moving the reference cannot
            // break the relationship on the other span.
            auto addDirection = [&](int adjacent) {
                const auto [other, otherPos] = reference(adjacent);
                const auto& a = poles.at(pole);
                const auto& b = poles.at(adjacent);
                const int guide = getHighestCurveIndex() + 1;
                Gui::cmdAppObjectArgs(
                    object,
                    "addGeometry(Part.LineSegment(App.Vector(%.17g,%.17g,0),App.Vector(%.17g,%.17g,0)),True)",
                    a.x, a.y, b.x, b.y
                );
                commands << "Sketcher.Constraint('Coincident'," << guide << ",1," << id << ","
                         << int(pos) << "),Sketcher.Constraint('Coincident'," << guide << ",2,"
                         << other << "," << int(otherPos) << "),";
                const bool tangent = directions[i] == Direction::Tangent;
                if (edge->is<Part::GeomLineSegment>()) {
                    commands << "Sketcher.Constraint('" << (tangent ? "Parallel" : "Perpendicular")
                             << "'," << guide << "," << target->GeoId << "),";
                }
                else {
                    commands << "Sketcher.Constraint('" << (tangent ? "TangentViaPoint" : "PerpendicularViaPoint")
                             << "'," << guide << "," << target->GeoId << "," << guide << ",1),";
                }
            };
            if (i > 0) {
                addDirection(pole - 1);
            }
            if (i + 1 < points.size()) {
                addDirection(pole + 1);
            }
        }
        if (commands.tellp() > 0) {
            Gui::cmdAppObjectArgs(object, "addConstraint([%s])", commands.str().c_str());
            if (sketchgui->getSketchObject()->solve() != 0) {
                throw Base::RuntimeError("Unable to solve the spline attachments");
            }
        }
    }

    // Saved endpoint links use start/end, while interior links and tangent
    // guides use aligned poles. Retarget them in one pass, even for swaps.
    void remapThroughReferences()
    {
        using namespace Sketcher;
        if (!orderChanged()) {
            return;
        }
        const int oldLast = originalSpline->countKnots() - 1;
        const int last = static_cast<int>(points.size()) - 1;
        std::vector<int> rows(oldLast + 1, -1);
        for (int i = 0; i <= last; ++i) {
            if (sourceRows[i] >= 0) {
                rows.at(sourceRows[i]) = i;
            }
        }
        auto* sketch = sketchgui->getSketchObject();
        const auto* curve = sketch->getGeometry<Part::GeomBSplineCurve>(editIndex);
        const auto poles = curve->getPoles();
        std::ostringstream commands;
        std::map<int, int> anchors;
        std::vector<std::unique_ptr<Constraint>> copies;
        std::vector<Constraint*> updated;
        std::vector<int> deleted;
        const auto constraints = sketch->Constraints.getValues();
        for (size_t index = 0; index < constraints.size(); ++index) {
            auto* c = constraints[index];
            if (c->First != editIndex && c->Second != editIndex && c->Third != editIndex) {
                updated.push_back(c);
                continue;
            }
            auto copy = std::unique_ptr<Constraint>(c->clone());
            bool drop = false;
            if (c->Type == InternalAlignment && c->Second == editIndex
                && (c->AlignmentType == BSplineControlPoint || c->AlignmentType == BSplineKnotPoint)) {
                const int old = c->InternalAlignmentIndex;
                const bool knot = c->AlignmentType == BSplineKnotPoint;
                const int anchor = knot ? old : (old + 1) / 3;
                if (anchor < 0 || anchor > oldLast) {
                    throw Base::RuntimeError("Invalid B-spline point reference");
                }
                const int row = rows[anchor];
                if (row < 0) {
                    drop = true;
                }
                else {
                    const int offset = old - 3 * anchor;
                    // A former endpoint can have only one adjacent handle.
                    copy->InternalAlignmentIndex = knot ? row : std::clamp(3 * row + offset, 0, 3 * last);
                }
            }
            for (size_t k = 0; k < c->getElementsSize(); ++k) {
                const auto ref = c->getElement(k);
                if (ref.GeoId != editIndex || (ref.Pos != PointPos::start && ref.Pos != PointPos::end)) {
                    continue;
                }
                const int row = rows[ref.Pos == PointPos::start ? 0 : oldLast];
                if (row < 0) {
                    drop = true;
                    break;
                }
                if (row == 0 || row == last) {
                    copy->setElement(k, GeoElementId(editIndex, row == 0 ? PointPos::start : PointPos::end));
                }
                else {
                    auto [entry, fresh] = anchors.try_emplace(row, -1);
                    if (fresh) {
                        entry->second = addPoleReference(editIndex, 3 * row, poles.at(3 * row), commands);
                    }
                    copy->setElement(k, GeoElementId(entry->second, PointPos::mid));
                }
            }
            if (drop) {
                deleted.push_back(static_cast<int>(index));
            }
            updated.push_back(copy.get());
            copies.push_back(std::move(copy));
        }
        if (copies.empty()) {
            return;
        }
        sketch->Constraints.setValues(updated);
        if (!deleted.empty()) {
            sketch->delConstraints(deleted, DeleteOption::NoSolve);
        }
        if (commands.tellp() > 0) {
            Gui::cmdAppObjectArgs(sketchgui->getObject(), "addConstraint([%s])", commands.str().c_str());
        }
    }

    bool commitExistingDraft()
    {
        if (!editedPoles && throughPoints == initialThroughPoints) {
            return true;
        }
        if (ShapeGeometry.empty()) {
            return false;
        }
        auto* sketch = sketchgui->getSketchObject();
        Gui::Command::openCommand(QT_TRANSLATE_NOOP("Command", "Edit Sketch B-Spline"));
        try {
            rememberMode(*ShapeGeometry.front());
            if (sketch->setGeometry(editIndex, ShapeGeometry.front().get()) != 0) {
                throw Base::RuntimeError("The spline is no longer available to edit");
            }
            remapThroughReferences();
            const auto status = sketch->solve();
            if (status != 0) {
                Base::Console().log("Spline edit rejected by Sketcher solver (status %d)\n", status);
                throw Base::RuntimeError("Cannot edit the spline with its current constraints");
            }
            sketch->recomputeFeature(true);
            Gui::Command::commitCommand();
            editedPoles = false;
            return true;
        }
        catch (const Base::Exception&) {
            Gui::Command::abortCommand();
            sketch->solve();
            Gui::NotifyError(sketchgui, QT_TRANSLATE_NOOP("Notifications", "B-spline"),
                QT_TRANSLATE_NOOP("Notifications", "The sketch constraints prevented this edit."));
            return false;
        }
    }

    void finishDraft()
    {
        if (points.size() < 2 || ShapeGeometry.empty()) {
            return;
        }
        if (originalSpline) {
            if (commitExistingDraft()) {
                DrawSketchHandler::quit();
            }
            return;
        }
        Gui::Command::openCommand(QT_TRANSLATE_NOOP("Command", "Add Sketch B-Spline"));
        if (throughPoints) {
            try {
                commandAddShapeGeometryAndConstraints();
                rememberCreationMode(getHighestCurveIndex());
                constrainThroughPoints(getHighestCurveIndex());
                sketchgui->getSketchObject()->recomputeFeature(true);
                Gui::Command::commitCommand();
            }
            catch (const Base::Exception&) {
                Gui::Command::abortCommand();
                Gui::NotifyError(sketchgui, QT_TRANSLATE_NOOP("Notifications", "B-spline"),
                    QT_TRANSLATE_NOOP("Notifications", "The spline could not be added to the sketch."));
                return;
            }
            DrawSketchHandler::quit();
            return;
        }
        const auto pointPos = constructionMethod() == ConstructionMethod::ControlPoints
            ? Sketcher::PointPos::mid : Sketcher::PointPos::start;
        try {
            for (size_t i = 0; i < points.size(); ++i) {
                const int geoId = getHighestCurveIndex() + 1;
                geoIds.push_back(geoId);
                if (!addGeometry(points[i], geoId, i == 0)) {
                    geoIds.clear();
                    AutoConstraints.clear();
                    return;
                }
                generateAutoConstraintsOnElement(draftSuggestions[i], geoId, pointPos);
            }
            distances.resize(points.size(), -1);
            removeRedundantAutoConstraints();
            createGeneratedAutoConstraints(false);
            executeCommands();
        }
        catch (const Base::Exception&) {
            Gui::Command::abortCommand();
            Gui::NotifyError(
                sketchgui,
                QT_TRANSLATE_NOOP("Notifications", "B-spline"),
                QT_TRANSLATE_NOOP("Notifications", "Unable to save the spline. Adjust its points and try again.")
            );
        }
        tryAutoRecomputeIfNotSolve(sketchgui->getSketchObject());
        if (draftCommitted) {
            DrawSketchHandler::quit();
            return;
        }
        geoIds.clear();
        AutoConstraints.clear();
        redrawDraft();
    }

    bool addPos()
    {
        addToVectors();
        return addGeometry(getLastPoint(), geoIds.back(), points.size() == 1);
    }

    void addToVectors()
    {
        points.push_back(prevCursorPosition);
        multiplicities.push_back(1);
        geoIds.push_back(getHighestCurveIndex() + 1);
        if (geoIds.size() != distances.size()) {
            distances.push_back(-1);
        }
    }

    bool addGeometry(Base::Vector2d pos, int geoId, bool firstPoint)
    {
        try {
            Gui::cmdAppObjectArgs(
                sketchgui->getObject(),
                constructionMethod() == ConstructionMethod::ControlPoints
                    ? "addGeometry(Part.Circle(App.Vector(%f,%f,0),App.Vector(0,0,1),10),True)"
                    : "addGeometry(Part.Point(App.Vector(%f,%f,0)),True)",
                pos.x,
                pos.y
            );


            if (constructionMethod() == ConstructionMethod::ControlPoints) {
                if (firstPoint) {  // First pole defaults to 1.0 weight
                    Gui::cmdAppObjectArgs(
                        sketchgui->getObject(),
                        "addConstraint(Sketcher.Constraint('Weight',%d,%f)) ",
                        geoId,
                        1.0
                    );
                }
                else {
                    Gui::cmdAppObjectArgs(
                        sketchgui->getObject(),
                        "addConstraint(Sketcher.Constraint('Equal',%d,%d)) ",
                        geoIds[0],
                        geoId
                    );
                }
            }
        }
        catch (const Base::Exception&) {
            Gui::NotifyError(
                sketchgui,
                QT_TRANSLATE_NOOP("Notifications", "Error"),
                QT_TRANSLATE_NOOP("Notifications", "Error adding B-spline pole/knot")
            );

            Gui::Command::abortCommand();

            sketchgui->getSketchObject()->solve();

            return false;
        }
        return true;
    }

    void changeConstructionMethode()
    {
        if (useCreationPanel) {
            redrawDraft();
            return;
        }
        // Restart the command
        Gui::Command::abortCommand();
        tryAutoRecomputeIfNotSolve(sketchgui->getSketchObject());
        Gui::Command::openCommand(QT_TRANSLATE_NOOP("Command", "Add Sketch B-Spline"));

        // Restore keyboard focus after command restart
        if (Gui::Document* doc = Gui::Application::Instance->activeDocument()) {
            if (Gui::MDIView* mdi = doc->getActiveView()) {
                mdi->setFocus();
            }
        }

        // Add the necessary alignment geometries and constraints
        for (size_t i = 0; i < geoIds.size(); ++i) {
            addGeometry(points[i], geoIds[i], i == 0);
        }

        // reapply the auto-constraints
        Sketcher::PointPos pointPos = constructionMethod() == ConstructionMethod::ControlPoints
            ? Sketcher::PointPos::mid
            : Sketcher::PointPos::start;
        if (!geoIds.empty()) {
            generateAutoConstraintsOnElement(sugConstraints[0], geoIds[0], pointPos);
        }

        size_t i = 1;
        for (auto& ac : sugConstraintsBackup) {
            if (i < geoIds.size()) {
                generateAutoConstraintsOnElement(ac, geoIds[i], pointPos);
            }
            ++i;
        }
    }

    Base::Vector2d getLastPoint()
    {
        return points.empty() ? Base::Vector2d() : points.back();
    }

    void createShape(bool onlyeditoutline) override
    {
        ShapeGeometry.clear();

        std::vector<Base::Vector3d> bsplinePoints3D;
        for (auto& point : points) {
            bsplinePoints3D.emplace_back(point.x, point.y, 0.0);
        }
        if (useCreationPanel && points.size() < 2) {
            return;
        }
        if (useCreationPanel && throughPoints) {
            std::vector<Base::Vector3d> poles;
            poles.emplace_back(points.front().x, points.front().y, 0.0);
            for (size_t i = 0; i + 1 < points.size(); ++i) {
                const auto span = BSplineThroughPoints::controls(points, handles, straightSpans, i);
                for (size_t j = 1; j < span.size(); ++j) {
                    poles.emplace_back(span[j].x, span[j].y, 0.0);
                }
            }
            std::vector<double> weights(poles.size(), 1.0);
            std::vector<double> knots(points.size());
            std::iota(knots.begin(), knots.end(), 0.0);
            std::vector<int> mults(points.size(), 3);
            mults.front() = mults.back() = 4;
            auto curve = std::make_unique<Part::GeomBSplineCurve>(poles, weights, knots, mults, 3);
            if (originalSpline) {
                auto replacement = std::unique_ptr<Part::GeomBSplineCurve>(
                    static_cast<Part::GeomBSplineCurve*>(originalSpline->clone())
                );
                replacement->setHandle(Handle(Geom_BSplineCurve)::DownCast(curve->handle()));
                curve = std::move(replacement);
            }
            else {
                Sketcher::GeometryFacade::setConstruction(curve.get(), isConstructionMode());
            }
            ShapeGeometry.emplace_back(std::move(curve));
            return;
        }
        if (originalSpline) {
            const auto* basis = poleBaseline ? poleBaseline.get() : originalSpline.get();
            auto draft = std::unique_ptr<Part::GeomBSplineCurve>(
                static_cast<Part::GeomBSplineCurve*>(basis->clone())
            );
            draft->setPoles(bsplinePoints3D);
            ShapeGeometry.emplace_back(std::move(draft));
            return;
        }

        double len = (prevCursorPosition - getLastPoint()).Length();
        if (onlyeditoutline && (points.empty() || len >= Precision::Confusion())) {
            bsplinePoints3D.emplace_back(prevCursorPosition.x, prevCursorPosition.y, 0.0);
        }
        if (bsplinePoints3D.size() < 2) {
            return;
        }

        if (constructionMethod() == ConstructionMethod::ControlPoints) {
            size_t vSize = bsplinePoints3D.size();
            size_t maxDegree = vSize - (periodic ? 0 : 1);
            size_t degree = std::min(maxDegree, SplineDegree);

            std::vector<double> weights(vSize, 1.0);
            std::vector<double> knots;
            std::vector<int> mults;
            if (!periodic) {
                for (size_t i = 0; i < vSize - degree + 1; ++i) {
                    knots.push_back(i);
                }
                mults.resize(vSize - degree + 1, 1);
                mults.front() = degree + 1;
                mults.back() = degree + 1;
            }
            else {
                for (size_t i = 0; i < vSize + 1; ++i) {
                    knots.push_back(i);
                }
                mults.resize(vSize + 1, 1);
            }

            auto bSpline = std::make_unique<Part::GeomBSplineCurve>(
                bsplinePoints3D,
                weights,
                knots,
                mults,
                degree,
                periodic
            );
            bSpline->setPoles(bsplinePoints3D);
            Sketcher::GeometryFacade::setConstruction(bSpline.get(), isConstructionMode());
            ShapeGeometry.emplace_back(std::move(bSpline));
        }
        else {
            try {
                std::vector<gp_Pnt> editCurveForOCCT;
                editCurveForOCCT.reserve(bsplinePoints3D.size());
                for (auto& p : bsplinePoints3D) {
                    editCurveForOCCT.emplace_back(p.x, p.y, 0.0);
                }

                // TODO: This maybe optimized by storing the spline as an attribute.
                auto bSpline = std::make_unique<Part::GeomBSplineCurve>();
                bSpline.get()->interpolate(editCurveForOCCT, periodic);

                Sketcher::GeometryFacade::setConstruction(bSpline.get(), isConstructionMode());
                ShapeGeometry.emplace_back(std::move(bSpline));
            }
            catch (const Standard_Failure&) {
                // Since it happens very frequently that the interpolation fails
                // it's sufficient to report this as log message to avoid to pollute
                // the output window
                Base::Console().log(std::string("drawBSplineToPosition"), "interpolation failed\n");
            }
        }
    }
};

template<>
auto DSHBSplineControllerBase::getState(int labelindex) const
{
    switch (labelindex) {
        case OnViewParameter::First:
        case OnViewParameter::Second:
            return SelectMode::SeekFirst;
            break;
        case OnViewParameter::Third:
        case OnViewParameter::Fourth:
            return SelectMode::SeekSecond;
            break;
        default:
            THROWM(Base::ValueError, "Label index without an associated machine state")
    }
}

template<>
void DSHBSplineController::firstKeyShortcut()
{
    auto value = toolWidget->getParameter(WParameter::First);
    toolWidget->setParameterWithoutPassingFocus(WParameter::First, value + 1);
}

template<>
void DSHBSplineController::secondKeyShortcut()
{
    auto value = toolWidget->getParameter(WParameter::First);
    if (value > 1.0) {  // NOLINT
        toolWidget->setParameterWithoutPassingFocus(WParameter::First, value - 1);
    }
}

template<>
void DSHBSplineController::thirdKeyShortcut()
{
    auto firstchecked = toolWidget->getCheckboxChecked(WCheckbox::FirstBox);
    toolWidget->setCheckboxChecked(WCheckbox::FirstBox, !firstchecked);
}

template<>
void DSHBSplineController::fourthKeyShortcut()
{
    handler->undoLastPoint();
}

template<>
void DSHBSplineController::configureToolWidget()
{
    if (!init) {  // Code to be executed only upon initialisation
        toolWidget->setNoticeVisible(true);
        toolWidget->setNoticeText(
            QApplication::translate("TaskSketcherTool_c1_bspline", "Press F to undo last point.")
        );

        QStringList names = {
            QApplication::translate("Sketcher_CreateBSpline", "From control points"),
            QApplication::translate("Sketcher_CreateBSpline", "From knots")
        };
        toolWidget->setComboboxElements(WCombobox::FirstCombo, names);

        toolWidget->setCheckboxLabel(
            WCheckbox::FirstBox,
            QApplication::translate("TaskSketcherTool_c1_bspline", "Periodic (R)")
        );
        toolWidget->setCheckboxToolTip(
            WCheckbox::FirstBox,
            QApplication::translate("TaskSketcherTool_c1_bspline", "Create a periodic B-spline.")
        );
        syncCheckboxToHandler(WCheckbox::FirstBox, handler->periodic);

        if (isConstructionMode()) {
            toolWidget->setComboboxItemIcon(
                WCombobox::FirstCombo,
                0,
                Gui::BitmapFactory().iconFromTheme("Sketcher_CreateBSpline_Constr")
            );
            toolWidget->setComboboxItemIcon(
                WCombobox::FirstCombo,
                1,
                Gui::BitmapFactory().iconFromTheme("Sketcher_CreateBSplineByInterpolation_Constr")
            );
            toolWidget->setCheckboxIcon(
                WCheckbox::FirstBox,
                Gui::BitmapFactory().iconFromTheme("Sketcher_Create_Periodic_BSpline_Constr")
            );
        }
        else {
            toolWidget->setComboboxItemIcon(
                WCombobox::FirstCombo,
                0,
                Gui::BitmapFactory().iconFromTheme("Sketcher_CreateBSpline")
            );
            toolWidget->setComboboxItemIcon(
                WCombobox::FirstCombo,
                1,
                Gui::BitmapFactory().iconFromTheme("Sketcher_CreateBSplineByInterpolation")
            );
            toolWidget->setCheckboxIcon(
                WCheckbox::FirstBox,
                Gui::BitmapFactory().iconFromTheme("Sketcher_Create_Periodic_BSpline")
            );
        }

        toolWidget->setParameterLabel(
            WParameter::First,
            QApplication::translate("ToolWidgetManager_p4", "Degree (+'U'/ -'J')")
        );
        toolWidget->configureParameterUnit(WParameter::First, Base::Unit());
        toolWidget->configureParameterMin(WParameter::First, 1.0);  // NOLINT
        toolWidget->configureParameterMax(WParameter::First, Geom_BSplineCurve::MaxDegree());
        toolWidget->configureParameterDecimals(WParameter::First, 0);
    }

    if (handler->creationWidget) {
        toolWidget->setComboboxVisible(WCombobox::FirstCombo, false);
    }
    if (handler->originalSpline) {
        toolWidget->setParameterVisible(WParameter::First, false);
        toolWidget->setCheckboxVisible(WCheckbox::FirstBox, false);
    }
    else if (handler->constructionMethod() == ConstructionMethod::ControlPoints) {
        toolWidget->setParameter(WParameter::First, handler->SplineDegree);
        toolWidget->setParameterVisible(WParameter::First, true);
    }
    else {
        // We still set the value in case user change of mode.
        toolWidget->setParameterWithoutPassingFocus(WParameter::First, handler->SplineDegree);
        toolWidget->setParameterVisible(WParameter::First, false);
    }

    onViewParameters[OnViewParameter::First]->setLabelType(Gui::SoDatumLabel::DISTANCEX);
    onViewParameters[OnViewParameter::Second]->setLabelType(Gui::SoDatumLabel::DISTANCEY);
    onViewParameters[OnViewParameter::Third]->setLabelType(
        Gui::SoDatumLabel::DISTANCE,
        Gui::EditableDatumLabel::Function::Dimensioning
    );
    onViewParameters[OnViewParameter::Fourth]->setLabelType(
        Gui::SoDatumLabel::ANGLE,
        Gui::EditableDatumLabel::Function::Dimensioning
    );
}

template<>
void DSHBSplineController::adaptDrawingToParameterChange(int parameterindex, double value)
{
    switch (parameterindex) {
        case WParameter::First:
            handler->SplineDegree = std::max(1, static_cast<int>(value));
            if (handler->useCreationPanel) {
                handler->redrawDraft();
            }
            break;
    }
}

template<>
void DSHBSplineController::adaptDrawingToCheckboxChange(int checkboxindex, bool value)
{
    switch (checkboxindex) {
        case WCheckbox::FirstBox:
            if (value && handler->throughPoints) {
                handler->changeMode(false);
            }
            handler->periodic = value;
            break;
    }

    handler->updateCursor();
    if (handler->useCreationPanel) {
        handler->redrawDraft();
    }
}

template<>
void DSHBSplineControllerBase::doEnforceControlParameters(Base::Vector2d& onSketchPos)
{
    switch (handler->state()) {
        case SelectMode::SeekFirst: {
            auto& firstParam = onViewParameters[OnViewParameter::First];
            auto& secondParam = onViewParameters[OnViewParameter::Second];

            if (firstParam->isSet) {
                onSketchPos.x = firstParam->getValue();
            }

            if (secondParam->isSet) {
                onSketchPos.y = secondParam->getValue();
            }
        } break;
        case SelectMode::SeekSecond: {
            auto& thirdParam = onViewParameters[OnViewParameter::Third];
            auto& fourthParam = onViewParameters[OnViewParameter::Fourth];

            if (handler->resetSeekSecond) {
                handler->resetSeekSecond = false;
                unsetOnViewParameter(thirdParam.get());
                unsetOnViewParameter(fourthParam.get());
                setFocusToOnViewParameter(OnViewParameter::Third);
                return;
            }

            Base::Vector2d prevPoint = handler->getLastPoint();

            Base::Vector2d dir = onSketchPos - prevPoint;
            if (dir.Length() < Precision::Confusion()) {
                dir.x = 1.0;  // if direction null, default to (1,0)
            }
            double length = dir.Length();

            if (thirdParam->isSet) {
                length = thirdParam->getValue();
                if (length < Precision::Confusion() && thirdParam->hasFinishedEditing) {
                    unsetOnViewParameter(thirdParam.get());
                    return;
                }

                onSketchPos = prevPoint + length * dir.Normalize();
                if (handler->points.size() == handler->distances.size()) {
                    handler->distances.push_back(length);
                }
                else {
                    // update in case it changed
                    handler->distances[handler->distances.size() - 1] = length;
                }
            }

            if (fourthParam->isSet) {
                double angle = Base::toRadians(fourthParam->getValue());
                onSketchPos.x = prevPoint.x + cos(angle) * length;
                onSketchPos.y = prevPoint.y + sin(angle) * length;
            }

            if (thirdParam->hasFinishedEditing && fourthParam->hasFinishedEditing
                && (onSketchPos - prevPoint).Length() < Precision::Confusion()) {
                unsetOnViewParameter(thirdParam.get());
                unsetOnViewParameter(fourthParam.get());
            }
        } break;
        default:
            break;
    }
}

template<>
void DSHBSplineController::adaptParameters(Base::Vector2d onSketchPos)
{
    switch (handler->state()) {
        case SelectMode::SeekFirst: {
            auto& firstParam = onViewParameters[OnViewParameter::First];
            auto& secondParam = onViewParameters[OnViewParameter::Second];

            if (!firstParam->isSet) {
                setOnViewParameterValue(OnViewParameter::First, onSketchPos.x);
            }

            if (!secondParam->isSet) {
                setOnViewParameterValue(OnViewParameter::Second, onSketchPos.y);
            }

            bool sameSign = onSketchPos.x * onSketchPos.y > 0.;
            firstParam->setLabelAutoDistanceReverse(!sameSign);
            secondParam->setLabelAutoDistanceReverse(sameSign);
            firstParam->setPoints(Base::Vector3d(), toVector3d(onSketchPos));
            secondParam->setPoints(Base::Vector3d(), toVector3d(onSketchPos));
        } break;
        case SelectMode::SeekSecond: {
            auto& thirdParam = onViewParameters[OnViewParameter::Third];
            auto& fourthParam = onViewParameters[OnViewParameter::Fourth];

            Base::Vector2d prevPoint;
            if (!handler->points.empty()) {
                prevPoint = handler->getLastPoint();
            }

            Base::Vector3d start = toVector3d(prevPoint);
            Base::Vector3d end = toVector3d(onSketchPos);
            Base::Vector3d vec = end - start;

            if (!thirdParam->isSet) {
                setOnViewParameterValue(OnViewParameter::Third, vec.Length());
            }

            double range = (onSketchPos - prevPoint).Angle();
            if (!fourthParam->isSet) {
                setOnViewParameterValue(
                    OnViewParameter::Fourth,
                    Base::toDegrees(range),
                    Base::Unit::Angle
                );
            }

            thirdParam->setPoints(start, end);
            fourthParam->setPoints(start, Base::Vector3d());
            fourthParam->setLabelRange(range);
        } break;
        default:
            break;
    }
}

template<>
void DSHBSplineController::computeNextDrawSketchHandlerMode()
{
    switch (handler->state()) {
        case SelectMode::SeekFirst: {
            auto& firstParam = onViewParameters[OnViewParameter::First];
            auto& secondParam = onViewParameters[OnViewParameter::Second];

            if (firstParam->hasFinishedEditing || secondParam->hasFinishedEditing) {
                double x = firstParam->getValue();
                double y = secondParam->getValue();
                handler->onButtonPressed(Base::Vector2d(x, y));
            }
        } break;
        case SelectMode::SeekSecond: {
            auto& thirdParam = onViewParameters[OnViewParameter::Third];
            auto& fourthParam = onViewParameters[OnViewParameter::Fourth];

            if (thirdParam->hasFinishedEditing && fourthParam->hasFinishedEditing) {
                handler->canGoToNextMode();  // its not going to next mode

                unsetOnViewParameter(thirdParam.get());
                unsetOnViewParameter(fourthParam.get());
            }
        } break;
        default:
            break;
    }
}


template<>
void DSHBSplineController::doConstructionMethodChanged()
{
    handler->changeConstructionMethode();

    syncConstructionMethodComboboxToHandler();
    bool byCtrlPoints = handler->constructionMethod() == ConstructionMethod::ControlPoints;
    toolWidget->setParameterVisible(WParameter::First, byCtrlPoints);

    handler->updateHint();
}


template<>
bool DSHBSplineControllerBase::resetOnConstructionMethodeChanged()
{
    return false;
}


template<>
void DSHBSplineController::addConstraints()
{

    App::DocumentObject* obj = handler->sketchgui->getObject();

    int firstCurve = handler->geoIds[0];

    Sketcher::PointPos pPos = handler->constructionMethod() == ConstructionMethod::ControlPoints
        ? Sketcher::PointPos::mid
        : Sketcher::PointPos::start;

    auto x0 = onViewParameters[OnViewParameter::First]->getValue();
    auto y0 = onViewParameters[OnViewParameter::Second]->getValue();

    auto x0set = onViewParameters[OnViewParameter::First]->isSet;
    auto y0set = onViewParameters[OnViewParameter::Second]->isSet;

    using namespace Sketcher;

    auto constraintToOrigin = [&]() {
        ConstraintToAttachment(GeoElementId(firstCurve, pPos), GeoElementId::RtPnt, x0, obj);
    };

    auto constraintx0 = [&]() {
        ConstraintToAttachment(GeoElementId(firstCurve, pPos), GeoElementId::VAxis, x0, obj);
    };

    auto constrainty0 = [&]() {
        ConstraintToAttachment(GeoElementId(firstCurve, pPos), GeoElementId::HAxis, y0, obj);
    };

    auto constraintlengths = [&](bool checkDof) {
        for (size_t i = 0; i < handler->geoIds.size() - 1; ++i) {
            bool dofOk = true;
            if (checkDof) {
                handler->diagnoseWithAutoConstraints();
                auto p1info = handler->getPointInfo(GeoElementId(handler->geoIds[i], pPos));
                auto p2info = handler->getPointInfo(GeoElementId(handler->geoIds[i + 1], pPos));

                int DoFs = p1info.getDoFs();
                DoFs += p2info.getDoFs();
                dofOk = DoFs > 0;
            }

            if (handler->distances[i + 1] > 0 && dofOk) {
                Gui::cmdAppObjectArgs(
                    obj,
                    "addConstraint(Sketcher.Constraint('Distance',%d,%d,%d,%d,%f)) ",
                    handler->geoIds[i],
                    static_cast<int>(pPos),
                    handler->geoIds[i + 1],
                    static_cast<int>(pPos),
                    handler->distances[i + 1]
                );
            }
        }
    };


    if (handler->AutoConstraints.empty()) {  // No valid diagnosis. Every constraint can be added.

        if (x0set && y0set && x0 == 0. && y0 == 0.) {
            constraintToOrigin();
        }
        else {
            if (x0set) {
                constraintx0();
            }

            if (y0set) {
                constrainty0();
            }
        }

        constraintlengths(false);
    }
    else {  // Valid diagnosis. Must check which constraints may be added.
        auto startpointinfo = handler->getPointInfo(GeoElementId(firstCurve, PointPos::start));

        if (x0set && startpointinfo.isXDoF()) {
            constraintx0();

            // ensure we have recalculated parameters after each constraint addition
            handler->diagnoseWithAutoConstraints();

            // get updated point position
            startpointinfo = handler->getPointInfo(GeoElementId(firstCurve, PointPos::start));
        }

        if (y0set && startpointinfo.isYDoF()) {
            constrainty0();
        }

        constraintlengths(true);
    }
}

}  // namespace SketcherGui


#endif  // SKETCHERGUI_DrawSketchHandlerBSpline_H
