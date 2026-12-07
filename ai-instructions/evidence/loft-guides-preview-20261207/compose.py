from pathlib import Path
from PySide6 import QtGui
root=Path('C:/Users/dgium/Documents/__Apps/_temp builds/FreeCAD-Plus/validation/loft-guides07')
def pair(left,right,filename,title1,title2):
    images=[QtGui.QImage(str(root/left)),QtGui.QImage(str(root/right))]
    width=sum(im.width() for im in images)+60
    height=max(im.height() for im in images)+95
    canvas=QtGui.QImage(width,height,QtGui.QImage.Format_RGB32);canvas.fill(QtGui.QColor('white'))
    p=QtGui.QPainter(canvas);p.setPen(QtGui.QColor('#203040'));p.setFont(QtGui.QFont('Segoe UI',13))
    x=20
    for im,title in zip(images,[title1,title2]):
        p.drawText(x,30,title);p.drawImage(x,75,im);x+=im.width()+20
    p.end();canvas.save(str(root/filename))
app=QtGui.QGuiApplication([])
pair('baseline/panel.png','candidate/panel.png','workflow-comparison.png','Current Loft','Proposed guide-curve workflow — UI prototype')
pair('candidate/no-guides.png','candidate/missing-intersection.png','selection-states.png','No guides — ordinary Loft','Missing intersection — completion blocked')
