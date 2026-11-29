// SPDX-License-Identifier: LGPL-2.1-or-later
#ifndef APP_DEPENDENT_RECOMPUTE_H
#define APP_DEPENDENT_RECOMPUTE_H

namespace App
{
class DocumentObject;

// Transient edit-session gate. The root itself remains recomputable; its
// downstream objects retain their shapes and touched state until released.
// No document properties, transactions or saved preferences are changed.
AppExport void deferDependentRecompute(DocumentObject* root, bool defer);
}
#endif
