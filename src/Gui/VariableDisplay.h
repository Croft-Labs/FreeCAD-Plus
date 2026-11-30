// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <App/DocumentObject.h>
#include <Base/Interpreter.h>
#include <CXX/Extensions.hxx>
#include <QString>

namespace Gui {
inline QString variableDisplayExpression(const App::DocumentObject* object, const std::string& text)
{
    if (!object || !object->isAttachedToDocument()) return QString::fromStdString(text);
    Base::PyGILStateLocker lock;
    try {
        Py::Module module(PyImport_ImportModule("freecad_plus.variables"), true);
        return QString::fromStdString(Py::String(module.callMemberFunction("property_expression",
            Py::TupleN(Py::Object(const_cast<App::DocumentObject*>(object)->getPyObject(), true),
                       Py::String(text)))).as_string());
    }
    catch (Py::Exception&) { PyErr_Clear(); }
    return QString::fromStdString(text);
}
// Presentation-only: canonical paths remain owned by native bindings/completion.
inline QString variableDisplayName(const App::DocumentObject* object, const std::string& path)
{
    if (!object || !object->isAttachedToDocument()
        || (!object->getPropertyByName("PlusVariableRegistry")
            && !object->getPropertyByName("Constraints"))) return {};
    Base::PyGILStateLocker lock;
    try {
        Py::Module module(PyImport_ImportModule("freecad_plus.variables"), true);
        auto* mutableObject = const_cast<App::DocumentObject*>(object);
        return QString::fromStdString(Py::String(module.callMemberFunction("property_name",
            Py::TupleN(Py::Object(mutableObject->getPyObject(), true), Py::String(path)))).as_string());
    }
    catch (Py::Exception&) { PyErr_Clear(); }
    return {};
}
}
