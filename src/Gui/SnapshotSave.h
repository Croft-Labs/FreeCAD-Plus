// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once

#include <optional>

namespace App {
class Document;
}

namespace Gui {
// nullopt for ordinary documents. Close prompts must save their named document.
std::optional<bool> savePlmSnapshot(App::Document* doc, bool includeChildren);
}
