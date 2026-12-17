# SPDX-License-Identifier: LGPL-2.1-or-later
"""Source selection, purchasing metadata and revision-specific work lists."""
from PySide6 import QtWidgets as W, QtCore as C
from . import procurement as p
from .plm_dialogs import table, add_row, selected, horizontal, button


def select_source(parent,catalog):
    dialog=W.QDialog(parent)
    dialog.setWindowTitle('Select source part')
    dialog.resize(860,540)
    layout=W.QVBoxLayout(dialog)
    search=W.QLineEdit()
    search.setPlaceholderText('Part number, name, dimensions or manufacturer')
    supplier=W.QComboBox()
    supplier.addItem('All manufacturers')
    layout.addLayout(horizontal(search,supplier))
    grid=table(['Number','Part name','Revision','Manufacturer','Dimensions'])
    layout.addWidget(grid)
    data=p.read(catalog)
    vendors=set()
    for r in catalog.components():
        record=data.get(r['part_id'],p.Record())
        if record.kind not in p.TYPES[:2] or r['disposition']=='abandoned':continue
        if record.manufacturer:vendors.add(record.manufacturer)
        add_row(grid,(r['part_number'],r['part_name'],r['label'],record.manufacturer,record.dimensions),r['id'])
    supplier.addItems(sorted(vendors))
    grid.setSortingEnabled(True)
    grid.sortItems(0,C.Qt.AscendingOrder)
    def update():
        words=search.text().casefold().split()
        for i in range(grid.rowCount()):
            text=' '.join(grid.item(i,k).text() for k in range(5)).casefold()
            grid.setRowHidden(i,not all(w in text for w in words) or bool(
                supplier.currentIndex() and grid.item(i,3).text()!=supplier.currentText()))
        grid.setCurrentCell(next((i for i in range(grid.rowCount()) if not grid.isRowHidden(i)),-1),0)
    search.textChanged.connect(update)
    supplier.currentIndexChanged.connect(update)
    actions=W.QDialogButtonBox(W.QDialogButtonBox.Ok|W.QDialogButtonBox.Cancel)
    actions.accepted.connect(lambda:dialog.accept() if selected(grid) else None)
    actions.rejected.connect(dialog.reject)
    grid.cellDoubleClicked.connect(lambda *_:dialog.accept())
    layout.addWidget(actions)
    update()
    search.setFocus()
    return selected(grid) if dialog.exec() else None


class Details(W.QWidget):
    changed=C.Signal()

    def __init__(self, parent,catalog,record=None):
        super().__init__(parent)
        self.catalog=catalog
        self.previous=record
        value=record or p.Record()
        self.source=value.source
        form=W.QFormLayout(self)
        form.setContentsMargins(0,0,0,0)
        self.kind=W.QComboBox()
        self.kind.addItems(p.TYPES if not record or value.source else p.TYPES[:3])
        self.kind.setCurrentText(value.kind)
        self.kind.setEnabled(not value.source)
        form.addRow('Procurement',self.kind)
        self.line=W.QWidget()
        row=W.QHBoxLayout(self.line)
        row.setContentsMargins(0,0,0,0)
        self.label=W.QLabel()
        self.label.setTextFormat(C.Qt.PlainText)
        self.label.setWordWrap(True)
        row.addWidget(self.label,1)
        if not record:row.addWidget(button('Browse…',self.choose))
        form.addRow('Source part',self.line)
        def field(caption,value):
            widget=W.QLineEdit(value)
            form.addRow(caption,widget)
            return widget
        self.manufacturer=field('Manufacturer',value.manufacturer)
        self.dimensions=field('Dimensions',value.dimensions)
        self.process=field('Modification',value.process)
        self.material=field('Material used ($)','' if value.material is None else f'{value.material/100:.2f}')
        self.labor=field('Work cost ($)','' if value.labor is None else f'{value.labor/100:.2f}')
        self.material.setPlaceholderText('Use purchase cost per item')
        for widget in (self.material,self.labor):widget.textChanged.connect(lambda:self.changed.emit())
        self.kind.currentTextChanged.connect(self.sync)
        self.sync()

    def choose(self):
        key=select_source(self,self.catalog)
        if key:self.source=key
        self.sync()

    def sync(self):
        modified=self.kind.currentText()==p.MODIFIED
        for field in (self.line,self.process):self.layout().setRowVisible(field,modified)
        for field in (self.material,self.labor):self.layout().setRowVisible(field,self.kind.currentIndex()>=2)
        for field in (self.manufacturer,self.dimensions):self.layout().setRowVisible(field,self.kind.currentIndex()==1)
        if self.source:
            r=self.catalog.revision(self.source)
            self.label.setText(f"{r['part_number']} · {r['part_name']} · {r['label']}")
        else:self.label.setText('Choose a checked-in source')
        self.changed.emit()

    def record(self):
        kind=self.kind.currentText()
        return p.Record(kind,self.source if kind==p.MODIFIED else '',
                        self.previous.occurrence if self.previous else '',
                        self.manufacturer.text().strip(),self.dimensions.text().strip(),
                        self.process.text().strip() if kind==p.MODIFIED else '',
                        p.amount(self.material.text()) if self.kind.currentIndex()>=2 else None,
                        p.amount(self.labor.text()) if self.kind.currentIndex()>=2 else None)


def show(browser):
    key=selected(browser.history) or selected(browser.parts)
    if key:
        return show_component(browser, browser.c, key, lambda: (browser.refresh(), browser.show_revision(key)))


def show_component(owner, catalog, key, changed):
    row=catalog.revision(key)
    pid=row['part_id']
    data=p.read(catalog)
    prices=p.plm_purchasing.purchases(catalog)
    dialog=W.QDialog(owner)
    dialog.resize(830,540)
    dialog.setWindowTitle('Procurement · '+row['part_number']+' · '+row['label'])
    layout=W.QVBoxLayout(dialog)
    tabs=W.QTabWidget()
    layout.addWidget(tabs)
    fields=Details(dialog,catalog,data.get(pid,p.Record()))
    tabs.addTab(fields,'Details')
    def cost(v):
        return '—' if v is None else f'${v:,.2f}'
    def refresh():
        try:
            buy,m,w,total=fields.record().costs(catalog,prices,pid)
            feedback.setText(f'Purchase per item  {cost(buy.each)}     Material  {cost(m)}     Work  {cost(w)}     Finished  {cost(total)}')
        except ValueError as e:feedback.setText(str(e))
    feedback=W.QLabel()
    feedback.setWordWrap(True)
    fields.layout().addRow(feedback)
    fields.changed.connect(refresh)
    refresh()
    for name,items in p.work_lists(catalog,key,data).items():
        grid=table(['Qty','Part number','Part name','Revision','Cost/item','Total','Operation / product','Material and quantity per part'],2)
        tabs.addTab(grid,name)
        for rid,q in items.items():
            child=catalog.revision(rid)
            info=data.get(child['part_id'],p.Record())
            buy,_,labor,total=info.costs(catalog,prices,child['part_id'])
            price=buy.each if name=='Shopping' else labor if name=='Modification' else total
            add_row(grid,(q,child['part_number'],child['part_name'],child['label'],cost(price),
                          cost(price*q if price is not None else None),(buy.url or '—') if name=='Shopping' else info.process,
                          p.physical_description(catalog,child) if name in ('Manufacturing','Modification') else ''),rid)
        grid.setSortingEnabled(True)
    def save():
        try:p.save(catalog,pid,fields.record(),fields.previous)
        except Exception as e:
            tabs.setCurrentIndex(0)
            feedback.setText(str(e))
            return
        dialog.accept()
        changed()
    if catalog.read_only:
        fields.setEnabled(False)
        layout.addLayout(horizontal(None, button('Close', dialog.reject)))
    else:
        layout.addLayout(horizontal(None,button('Cancel',dialog.reject),button('Save details',save,True)))
    dialog.exec()
