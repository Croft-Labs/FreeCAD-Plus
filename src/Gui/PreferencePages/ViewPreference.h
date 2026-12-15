// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once

#include <QVariant>
#include <Gui/PrefWidgets.h>

namespace Gui::ViewPreference
{
// The preferences dialog saves every page. These specific controls notify
// open view providers, which may have their own per-object values. Compare
// against the actual restored control, including rounding and UI defaults.
inline QVariant value(const PrefCheckBox* box)
{
    return box->isChecked();
}

inline QVariant value(const PrefDoubleSpinBox* box)
{
    return box->value();
}

inline QVariant value(const PrefColorButton* button)
{
    return button->color();
}

template<class Widget>
void restore(Widget* widget)
{
    widget->onRestore();
    widget->setProperty("loadedViewPreference", value(widget));
}

template<class Widget>
bool saveIfChanged(Widget* widget)
{
    if (widget->property("loadedViewPreference") == value(widget)) {
        return false;
    }
    widget->onSave();
    widget->setProperty("loadedViewPreference", value(widget));
    return true;
}
}  // namespace Gui::ViewPreference
