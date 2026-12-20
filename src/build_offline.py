from pathlib import Path
import pandas as pd,json
from plotly.offline import get_plotlyjs
from prepare import LIMITS,ROOT,CLEAN,RAW
D=ROOT/'dashboard'
def arr(df,cols):return df[cols].to_json(orient='values',double_precision=4)
c=pd.read_csv(CLEAN/'city_daily.csv');s=pd.read_csv(CLEAN/'station_daily.csv');m=pd.read_csv(CLEAN/'city_lookup.csv');p=list(LIMITS)
parts={'CSS':(D/'assets/style.css').read_text(),'PLOTLY':get_plotlyjs(),'DATA':arr(c,['City','Date','Season','AQI_Band','AQI','PoorPlus','AQI_Valid','ReviewFlag','ReportingStations']+[x+'_Breach' for x in p]+p),'ST':arr(s,['City','Date','Season','StationId','AQI','PoorPlus']),'META':arr(m,['City','State','Latitude','Longitude','Population2011']),'OUTLINE':(RAW/'india_outline.json').read_text(),'JS':(D/'engine.js').read_text()}
t=(D/'template.html').read_text();
for k,v in parts.items():t=t.replace('__'+k+'__',v)
(D/'Air_Quality_Atlas.html').write_text(t,encoding='utf-8')
