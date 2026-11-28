// SPDX-License-Identifier: LGPL-2.1-or-later
#ifndef GUI_INLINE_DIMENSION_H
#define GUI_INLINE_DIMENSION_H

#include <QWidget>
#include <Base/Interpreter.h>
#include "PythonWrapper.h"

namespace Gui::InlineDimension
{
inline QWidget* valueWidget(QWidget* editor)
{
    if (editor && editor->property("PlusDimensionEditor").toBool()) {
        return editor->findChild<QWidget*>(QStringLiteral("PlusPropertyQuantity"));
    }
    return editor;
}

inline QWidget* wrap(QWidget* field)
{
    if (!field || !field->inherits("Gui::QuantitySpinBox")) return field;
    Base::PyGILStateLocker lock;
    try {
        PythonWrapper wrapper;
        wrapper.loadWidgetsModule();
        Py::Module module(PyImport_ImportModule("freecad_plus.dimension_formula"), true);
        Py::Tuple args(1);
        args[0] = wrapper.fromQWidget(field);
        auto result = module.callMemberFunction("property_editor", args);
        if (auto widget = qobject_cast<QWidget*>(wrapper.toQObject(result))) return widget;
    }
    catch (Py::Exception&) { PyErr_Print(); }
    return field;
}

inline bool activate(QWidget* field)
{
    if (!field->property("PlusDimensionActions").toBool()) return false;
    Base::PyGILStateLocker lock;
    try {
        PythonWrapper wrapper;
        wrapper.loadWidgetsModule();
        Py::Module module(PyImport_ImportModule("freecad_plus.dimension_formula"), true);
        Py::Tuple args(1);
        args[0] = wrapper.fromQWidget(field);
        return module.callMemberFunction("activate_native", args).isTrue();
    }
    catch (Py::Exception&) { PyErr_Print(); }
    return false;
}

inline bool finish(QWidget* editor, bool cancel = false)
{
    if (!editor || !editor->property("PlusDimensionEditor").toBool()) return true;
    Base::PyGILStateLocker lock;
    try {
        PythonWrapper wrapper;
        wrapper.loadWidgetsModule();
        Py::Module module(PyImport_ImportModule("freecad_plus.dimension_formula"), true);
        Py::Tuple args(2);
        args[0] = wrapper.fromQWidget(editor);
        args[1] = Py::Boolean(cancel);
        return module.callMemberFunction("finish_property", args).isTrue();
    }
    catch (Py::Exception&) { PyErr_Print(); }
    return false;
}
}
#endif
