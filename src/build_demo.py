"""Generate a five-minute captioned visual walkthrough from actual project output."""
from pathlib import Path
import subprocess,tempfile,textwrap
from PIL import Image,ImageDraw,ImageFont
from prepare import ROOT
D=ROOT/'demo';V=ROOT/'validation';F=ROOT/'figures'
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
slides=[
('01 · Purpose','Air Quality Atlas',F/'09_map.png','Group 02 asks where pollution investigations should begin, when seasonal risk rises, and which pollutants warrant attention. The audience is a city environment officer and public-health researcher. This is historical decision support, not current air quality advice.'),
('02 · Data preparation','Keep missingness visible',F/'12_missingness.png','The full supplied data include 29,531 city-day records and 108,035 station-day records. City and station facts are kept separate. State metadata are joined by unique keys. Missing values are not filled with zeros, and above-range AQI values are flagged rather than silently deleted.'),
('03 · Executive view','Five KPIs at a glance',V/'overview.png','The executive dashboard shows 24,850 reported AQI days, 26 percent Poor-or-worse observations, a valid-range median AQI of 116, 39 percent PM2.5 exceedance, and 84.1 percent completeness. The filters change the evidence scope.'),
('04 · City priority','Where and when to investigate',F/'03_city_rank.png','Ahmedabad leads at 81.9 percent and Delhi follows at 65.1 percent. A minimum of 30 reported days is required for ranking. Verify extreme readings and compare completeness before deciding. Click a ranking bar in the dashboard to choose a city.'),
('05 · Seasonality','Prepare ahead of winter',F/'02_boxplot.png','Winter has a 43 percent Poor-or-worse share, compared with 10.6 percent in monsoon months. Delhi shows the same directional contrast. Select a season to explore the change; calendar seasons are not a substitute for measured weather.'),
('06 · Pollutants','Particulate measurements matter',F/'11_pollutants.png','PM10 and PM2.5 are the most frequently exceeded of the five compatible daily standards. On Poor-or-worse observations where they are measured, their exceedance rates reach 96.2 and 89.3 percent. The denominators differ, and these are not causal contributions.'),
('07 · Analytical view','Inspect pollutant and anomaly evidence',V/'analysis.png','The analytical dashboard includes a pollutant selector, city-season heatmap, distribution, scatter, anomaly timeline and review table. Click a city cell or select a pollutant; the views share the selection. Click an anomaly date to inspect relevant records.'),
('08 · Visual analytics','Transparent anomaly screening',F/'13_anomalies.png','City-specific robust log AQI scoring identifies 40 high anomalies within the official range. A separate flag identifies 543 readings above 500. The total is 583 review records. This is a historical screening rule, not a forecasting model.'),
('09 · Geographic view','Drill into station evidence',V/'geographic.png','The geographic dashboard locates approximate city centres and provides station-level evidence. Delhi station DL028 has 79.1 percent Poor-or-worse among 1,472 reported days. Municipal population is 2011 context only; no individual exposure is estimated.'),
('10 · Resolution','Prioritize, verify, investigate',F/'06_trend.png','The environment officer should prepare for seasonal risk and verify flagged station data. The researcher should compare consistent city panels and investigate particulate co-occurrence with additional weather and emissions evidence. The project is reproducible, with notebooks, dashboards, a data story and a transparent AI disclosure.')]

def draw_slide(i,section,title,image,text,path):
 im=Image.new('RGB',(1280,720),'#f3f6f5');d=ImageDraw.Draw(im);d.rectangle((0,0,1280,116),fill='#15343d');d.rectangle((0,116,1280,121),fill='#27a39b');d.text((42,24),section,font=ImageFont.truetype(bold,19),fill='#a8d5d0');d.text((42,52),title,font=ImageFont.truetype(bold,33),fill='white');d.rounded_rectangle((42,145,795,650),radius=13,fill='white',outline='#cddbd9',width=2);src=Image.open(image).convert('RGB');
 if image.parent==V:
  # Crop the upper part of the real browser screenshot for readability.
  src=src.crop((0,0,min(src.width,1440),min(src.height,1120)))
 src.thumbnail((725,480));im.paste(src,(42+(753-src.width)//2,145+(505-src.height)//2));d.rounded_rectangle((817,145,1238,650),radius=13,fill='#e4f0ee');d.text((839,166),'Key explanation',font=ImageFont.truetype(bold,21),fill='#007f86');f=ImageFont.truetype(font,20);y=213
 for line in textwrap.wrap(text,width=33):d.text((839,y),line,font=f,fill='#18313c');y+=29
 d.text((42,678),'DSC327 · GROUP 02  /  AI-generated captioned rehearsal walkthrough',font=ImageFont.truetype(font,16),fill='#546b75');d.text((1192,678),f'{i:02d}/10',font=ImageFont.truetype(bold,16),fill='#546b75');im.save(path)
with tempfile.TemporaryDirectory() as t:
 t=Path(t);clips=[]
 for i,(sec,title,img,text) in enumerate(slides,1):
  png=t/f'{i}.png';wav=t/f'{i}.wav';mp4=t/f'{i}.mp4';draw_slide(i,sec,title,img,text,png);subprocess.run(['espeak','-s','145','-w',str(wav),text],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  subprocess.run(['ffmpeg','-y','-loglevel','error','-loop','1','-framerate','5','-i',str(png),'-i',str(wav),'-af','apad','-t','30','-c:v','libx264','-preset','ultrafast','-tune','stillimage','-pix_fmt','yuv420p','-c:a','aac','-ar','44100','-ac','1','-b:a','64k',str(mp4)],check=True);clips.append(mp4)
 listfile=t/'list.txt';listfile.write_text('\n'.join('file '+str(p) for p in clips));subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',str(listfile),'-c','copy','-movflags','+faststart',str(D/'Air_Quality_Atlas_5min_Demo.mp4')],check=True)
print('Demo created')
