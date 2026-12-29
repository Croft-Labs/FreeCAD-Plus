# SPDX-License-Identifier: LGPL-2.1-or-later
"""Drive the Assembly and History batch controls against disposable objects."""

import FreeCAD as App
from PySide6 import QtCore, QtTest, QtWidgets

from freecad_plus import assembly_visibility, display, document, editing, hierarchy, panel


def item_for(tree, obj):
    matches = []
    iterator = QtWidgets.QTreeWidgetItemIterator(tree, QtWidgets.QTreeWidgetItemIterator.NotHidden)
    while (item := iterator.value()) is not None:
        row = item.data(0, panel._ROLE)
        if row is not None and (row.ref == panel.identity(obj) or
                                row.path and row.path[-1] == panel.identity(obj)):
            if tree.visualItemRect(item).intersects(tree.viewport().rect()):
                matches.append(item)
        iterator += 1
    if len(matches) != 1:
        raise AssertionError(f"Expected one visible row for {obj.Label}, found {len(matches)}")
    return matches[0]


def eye_rect(tree, item, is_assembly):
    if is_assembly:
        return assembly_visibility.eye_rect(tree, item)
    row = tree.visualItemRect(item)
    return QtCore.QRect(tree.columnViewportPosition(1), row.top(), tree.columnWidth(1), row.height())


def select_rows(ui, tree, objects, is_assembly):
    for index, obj in enumerate(objects):
        item = item_for(tree, obj)
        row = tree.visualItemRect(item)
        eye = eye_rect(tree, item, is_assembly)
        x = eye.right() + 14 if is_assembly else tree.columnViewportPosition(0) + tree.columnWidth(0) // 2
        ui.click(tree.viewport(), QtCore.QRect(x, row.center().y(), 1, 1),
                 modifiers=QtCore.Qt.ControlModifier if index else QtCore.Qt.NoModifier)
    assert all(item_for(tree, obj).isSelected() for obj in objects)
    assert len(tree.selectedItems()) == len(objects)


def check_batch(ui, output, progress, route):
    is_assembly = route == "assembly-batch"
    directory = output / route
    directory.mkdir()
    doc = document.new_document("Disposable Components")
    try:
        root = document.validate(doc)
        owner = root.Definitions[0]
        owner.Label = "Batch test owner"
        definitions = []
        objects = []
        for name in ("Alpha", "Bravo", "Unselected"):
            if is_assembly:
                definition = hierarchy.create_definition(doc, name)
                definition.newObject("Part::Box", name + "Box")
                definitions.append(definition.Name)
                objects.append(hierarchy.add_instance(owner, definition))
            else:
                objects.append(owner.newObject("Sketcher::SketchObject", "Sketch" + name))
                objects[-1].Label = name
        chosen = objects[:2]
        if is_assembly:
            display.set_state(owner, chosen[1], shown=False)
        else:
            chosen[1].Visibility = False
        doc.recompute()
        top = root.Group[0]
        editing.edit((top,))
        dock = panel.show_panel()
        dock.refresh()
        index = 1 if is_assembly else 2
        bar = dock.tabs.tabBar()
        progress(output, "action_started", action=route + "-select")
        ui.click(bar, bar.tabRect(index))
        tree = dock.trees[index]
        QtTest.QTest.qWait(250)
        assert tree.isVisible()
        select_rows(ui, tree, chosen, is_assembly)

        def visibility():
            current = [item_for(tree, obj) for obj in objects]
            return ([item.data(0, panel._ROLE + 4)[0] for item in current] if is_assembly
                    else [obj.Visibility for obj in objects])

        assert visibility() == [True, False, True], visibility()
        for shown in (False, True):
            progress(output, "action_started", action=route + ("-show" if shown else "-hide"))
            item = item_for(tree, chosen[0])
            ui.click(tree.viewport(), eye_rect(tree, item, is_assembly))
            QtTest.QTest.qWait(200)
            assert visibility() == [shown, shown, True], (visibility(), dock.message.text())
            assert len(tree.selectedItems()) == 2, "Eye click lost the multi-row selection"

        names = [obj.Name for obj in objects]
        title = "Remove selected instances?" if is_assembly else "Delete selected features?"
        for commit in (False, True):
            progress(output, "action_started", action=route + ("-confirm" if commit else "-cancel"))
            if commit:
                assert all(item_for(tree, obj).isSelected() for obj in chosen)
                select_rows(ui, tree, chosen, is_assembly)
            def review(dialog):
                assert dialog.windowTitle() == title, dialog.windowTitle()
                listing = dialog.findChild(QtWidgets.QListWidget)
                assert listing.count() == len(chosen)
                labels = [listing.item(i).text() for i in range(listing.count())]
                assert any("Alpha" in label for label in labels)
                assert any("Bravo" in label for label in labels)
                assert all("Unselected" not in label for label in labels)
                buttons = dialog.findChild(QtWidgets.QDialogButtonBox)
                cancel = buttons.button(QtWidgets.QDialogButtonBox.Cancel)
                assert cancel.isDefault()
                dialog.grab().save(str(directory / "confirmation.png"))
                button = next(btn for btn in buttons.buttons()
                              if buttons.buttonRole(btn) == QtWidgets.QDialogButtonBox.DestructiveRole) if commit else cancel
                ui.click(button)

            try:
                ui.dialog_after(lambda: ui.shortcut(QtCore.Qt.Key_Delete, QtCore.Qt.NoModifier), review)
            except AssertionError as error:
                raise AssertionError(f"{error}. Components status: {dock.message.text()}") from error
            QtTest.QTest.qWait(200)
            assert [doc.getObject(name) is not None for name in names] == [not commit, not commit, True], dock.message.text()
        assert all(doc.getObject(name) is not None for name in definitions)
        assert item_for(tree, objects[-1]).isSelected() is False
    except Exception:
        ui.screenshot().save(str(directory / "failure.png"))
        raise
    finally:
        App.closeDocument(doc.Name)
