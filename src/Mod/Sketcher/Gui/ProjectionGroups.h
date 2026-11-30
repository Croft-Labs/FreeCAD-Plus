// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <App/PropertyStandard.h>
#include <Mod/Sketcher/App/ExternalGeometryFacade.h>
#include <Mod/Sketcher/App/SketchObject.h>

namespace SketcherGui {
// Reuse the display-only operation selection path; never add solver constraints.
inline bool isProjectionGroup(const std::string& group) { return group.starts_with("Projection:"); }
struct ProjectionRow {
    std::string group;
    QString label;
    std::vector<int> members;
    bool visible = true;
};
inline std::vector<ProjectionRow> projectionRows(const Sketcher::SketchObject* sketch)
{
    std::vector<ProjectionRow> rows;
    auto* property = dynamic_cast<App::PropertyMap*>(sketch->getPropertyByName("ProjectionDefinitions"));
    if (!property) return rows;
    std::map<QString, int> index;
    const auto& geometry = sketch->ExternalGeo.getValues();
    for (size_t i = 2; i < geometry.size(); ++i)
        index[QString::number(Sketcher::ExternalGeometryFacade::getFacade(geometry[i])->getId())] = -int(i)-1;
    for (const auto& [key, json] : property->getValues()) {
        const auto record = QJsonDocument::fromJson(QByteArray::fromStdString(json)).object();
        if (record.value(QStringLiteral("version")).toInt() != 1) continue;
        ProjectionRow row;
        row.group = "Projection:" + key;
        row.visible = record.value(QStringLiteral("visible")).toBool(true);
        std::set<std::string> refs;
        std::set<int> members;
        for (const auto& member : record.value(QStringLiteral("members")).toArray()) {
            if (auto it = index.find(member.toString()); it != index.end()) {
                members.insert(it->second);
                const auto ref = Sketcher::ExternalGeometryFacade::getFacade(geometry[-it->second-1])->getRef();
                if (!ref.empty()) refs.insert(ref);
            }
        }
        for (size_t i = 2; i < geometry.size(); ++i)
            if (refs.contains(Sketcher::ExternalGeometryFacade::getFacade(geometry[i])->getRef())) members.insert(-int(i)-1);
        row.members.assign(members.begin(), members.end());
        row.label = record.value(QStringLiteral("label")).toString(QStringLiteral("External projection"))
            + QStringLiteral(" — %1 curves").arg(row.members.size());
        if (!row.members.empty()) rows.push_back(std::move(row));
    }
    return rows;
}
}
