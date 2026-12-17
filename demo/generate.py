"""Synthetic documents. Run with the backend environment."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit

def write(name,title,pages):
 c=Canvas(str(Path(__file__).parent/(name+'.pdf')),pagesize=A4,invariant=1)
 c.setTitle(title)
 for number,rows in enumerate(pages,1):
  c.setFillColorRGB(.01,.34,.29)
  c.rect(0,770,600,80,fill=1,stroke=0)
  c.setFillColorRGB(1,1,1)
  c.setFont("Helvetica-Bold",12)
  c.drawString(46,802,"SYNTHETIC SAMPLE    /    "+name.upper())
  c.setFillColorRGB(.07,.14,.17)
  c.setFont("Helvetica-Bold",22)
  c.drawString(46,710,title)
  y=640
  for row in rows:
   c.setFont("Helvetica",14)
   for line in simpleSplit(row,"Helvetica",14,496):
    c.drawString(46,y,line)
    y-=23
   y-=32
  c.setFont("Helvetica",10)
  c.drawString(46,40,f"Fictional company: Aster Electricals    /    For training only    /    Page {number}")
  c.showPage()
 c.save()
for v,amount,day in [(1,25,12),(2,40,19)]:
 write(f"Electrical-AMC-v{v}","Electrical maintenance contract",[
 ["1. Eligibility criteria",f"Minimum annual turnover: INR {amount} lakh for FY 2025-26.","Active GST registration is required.","At least 2 years of electrical maintenance experience required."],
 ["2. Submission checklist","Valid ISO 9001 certificate required.","Manufacturer authorization letter required.",f"Submission deadline: 2027-03-{day}."]])
write('Turnover','Audited financial statement',[["Annual turnover: INR 32 lakh for FY 2025-26."]])
write('GST','Tax registration record',[["GST registration: active. GSTIN: DEMO-GST-001."]])
write('Experience','Completion letter',[["Electrical maintenance experience: 3 years."]])
write('ISO','Quality management',[["ISO 9001 certificate. Valid until 2025-03-31."]])
