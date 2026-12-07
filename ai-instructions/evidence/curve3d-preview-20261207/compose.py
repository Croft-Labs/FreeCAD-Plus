from pathlib import Path
import json
from PySide6 import QtGui
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/validation/curve3d07')
app=QtGui.QGuiApplication([])
def pair(left,right,filename,titles):
    images=[QtGui.QImage(str(root/left)),QtGui.QImage(str(root/right))]
    canvas=QtGui.QImage(sum(i.width() for i in images)+60,max(i.height() for i in images)+100,QtGui.QImage.Format_RGB32)
    canvas.fill(QtGui.QColor('white'));p=QtGui.QPainter(canvas);p.setPen(QtGui.QColor('#203040'));p.setFont(QtGui.QFont('Segoe UI',13));x=20
    for im,title in zip(images,titles):
        p.drawText(x,30,title);p.drawImage(x,75,im);x+=im.width()+20
    p.end();canvas.save(str(root/filename))
pair('baseline/panel.png','candidate/panel.png','comparison.png',['Existing Draft B-Spline','Proposed 3D Curve · Through Points'])
pair('candidate/coordinates.png','candidate/point-on-curve.png','point-definitions.png',['Coordinate point — editable XYZ','Point on curve — linked edge position'])
pair('candidate/empty.png','candidate/missing-reference.png','validation-states.png',['Empty task — no curve created','Missing reference — draft retained'])
a=json.loads((root/'baseline/result.json').read_text());b=json.loads((root/'candidate/result.json').read_text())
assert a['shared_module_hashes']==b['shared_module_hashes']
assert a['native_geometry']==b['native_geometry']
print('Shared-module hashes and native geometry match in baseline and candidate.')
