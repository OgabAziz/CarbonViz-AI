"""Génère le schéma CarbonViz-AI (PNG 3000 × 1800).
Installation : python -m pip install Pillow
Usage : python generate_architecture.py [chemin/architecture.png]
Aucune dépendance réseau. Les polices système sont détectées automatiquement.
"""
from pathlib import Path
import math
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 3000, 1800
BG = "#0B1120"
PANEL = "#111C30"
TEXT = "#F1F5F9"
MUTED = "#A8B8CE"
GREEN = "#43DBC0"
BLUE = "#70B8FF"
PURPLE = "#BAA5FF"
AMBER = "#F7C578"
SLATE = "#859AB7"
LINE = "#263751"

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

def font(size, bold=False, mono=False):
    if mono:
        candidates = ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "DejaVuSansMono.ttf"]
    elif bold:
        candidates = ["C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"]
    else:
        candidates = ["C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf"]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)

def txt(x, y, s, size=28, color=TEXT, bold=False, mono=False, anchor="lt"):
    d.text((x,y), s, fill=color, font=font(size,bold,mono), anchor=anchor)

def pill(x,y,s,color):
    f=font(22,True)
    width=d.textlength(s,font=f)+32
    d.rounded_rectangle((x,y,x+width,y+40),radius=12,fill="#17263C")
    txt(x+16,y+20,s,22,color,True,anchor="lm")

def panel(box, accent, category, title, subtitle=None, title_size=38):
    x,y,r,b=box
    d.rounded_rectangle((x,y,r,b), radius=24,fill=PANEL,outline=LINE,width=3)
    d.rounded_rectangle((x+2,y+24,x+9,b-24),radius=3,fill=accent)
    txt(x+30,y+27,category.upper(),22,accent,True)
    txt(x+30,y+66,title,title_size,TEXT,True)
    if subtitle:
        txt(x+30,y+119,subtitle,27,MUTED)

def rows(x,y,lines,size=27,step=42,color=MUTED):
    for i,s in enumerate(lines):
        txt(x,y+i*step,s,size,color)

def arrow(points,color=SLATE,both=False,dashed=False):
    def segment(a,b):
        if not dashed:
            d.line((a,b), fill=color,width=5)
        else:
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=math.hypot(dx,dy)
            for k in range(0,int(length),24):
                e=min(k+13,length)
                p=(a[0]+dx*k/length,a[1]+dy*k/length)
                q=(a[0]+dx*e/length,a[1]+dy*e/length)
                d.line((p,q),fill=color,width=5)
    for a,b in zip(points,points[1:]):
        segment(a,b)
    def head(a,b):
        ang=math.atan2(b[1]-a[1],b[0]-a[0])
        end=b
        left=(b[0]-20*math.cos(ang)+10*math.sin(ang),b[1]-20*math.sin(ang)-10*math.cos(ang))
        right=(b[0]-20*math.cos(ang)-10*math.sin(ang),b[1]-20*math.sin(ang)+10*math.cos(ang))
        d.polygon([end,left,right],fill=color)
    head(points[-2],points[-1])
    if both:
        head(points[1],points[0])

def label(x,y,s,color=SLATE,size=23):
    # Centré sur x, y = haut ; fond opaque pour la lisibilité.
    f=font(size,True)
    lines=s.split("\n")
    ww=max(d.textlength(t,font=f) for t in lines)+18
    hh=len(lines)*(size+6)+8
    d.rounded_rectangle((x-ww/2,y-4,x+ww/2,y+hh),radius=8,fill=BG)
    for i,t in enumerate(lines):
        txt(x,y+i*(size+6),t,size,color,True,anchor="mt")

# En-tête
txt(90,53,"CarbonViz-AI",70,TEXT,True)
txt(92,137,"Architecture fonctionnelle  ·  Assistant analytique local sur les émissions de CO₂",32,MUTED)
d.line((90,194,2910,194),fill=LINE,width=2)
pill(2465,81,"M2 IA  /  AGENTIC DATAVIZ",GREEN)

# Modules auxiliaires de l'agent
panel((680,245,970,418),PURPLE,"Modèle local","Ollama",title_size=35)
txt(710,365,"Qwen3:8b",28,PURPLE,True)
panel((1000,245,1280,418),PURPLE,"Mémoire","MemorySaver",title_size=30)
txt(1030,365,"Par thread_id",25,MUTED)

# Interface
panel((90,530,500,870),GREEN,"01  Interface","app.py","Streamlit")
rows(120,695,["Chat conversationnel","Dashboard interactif","Historique et traces"],27,43)
# Agent principal
panel((680,530,1280,870),GREEN,"02  Orchestration","agent.py","LangGraph ReAct")
rows(710,695,["Sélection des outils et paramètres","Boucle outil → résultat → décision","Extraction des ToolMessage"],27,40)
pill(710,819,"6 OUTILS DISPONIBLES",GREEN)
# Client MCP
panel((1460,530,1900,768),BLUE,"03  Client MCP","MultiServerMCPClient",title_size=29)
rows(1490,650,["Découverte et appels d’outils","Transport stdio"],24,38)
# Serveur
panel((2090,365,2910,920),BLUE,"04  Serveur analytique","mcp_carbonviz_server.py","FastMCP  ·  5 outils MCP",title_size=36)
tools=["get_dataset_info","get_top_emitters","get_country_history","compare_countries","get_country_statistics"]
for i,name in enumerate(tools):
    y=535+i*54
    d.rounded_rectangle((2120,y,2880,y+44),radius=9,fill="#16263C")
    txt(2138,y+22,f"{i+1:02d}",21,BLUE,True,anchor="lm")
    txt(2200,y+22,name,28,TEXT,mono=True,anchor="lm")
txt(2120,838,"Retours : chaînes JSON  ·  Validation des paramètres",26,MUTED)

# Branche visualisation locale
panel((1460,1020,1900,1270),PURPLE,"05  Outil local","viz.py","make_dashboard",title_size=37)
rows(1490,1180,["Plotly : 3 KPI + 3 graphiques","Génération et export HTML"],24,36)
# Formatage
panel((680,1100,1280,1340),GREEN,"06  Restitution","response_formatter.py",title_size=32)
rows(710,1220,["Rendu déterministe des résultats","Markdown · tableaux · erreurs"],28,40)
# Sources
panel((2090,1050,2440,1240),AMBER,"Moteur SQL","DuckDB",title_size=36)
txt(2120,1170,"Requêtes analytiques",23,MUTED)
panel((2570,1050,2910,1240),AMBER,"Source de données","OWID CSV",title_size=36)
txt(2600,1170,"owid_co2.csv",27,MUTED,mono=True)
d.rounded_rectangle((2090,1280,2910,1414),radius=18,outline=LINE,width=2,fill="#101A2A")
txt(2120,1300,"Périmètre analytique",24,AMBER,True)
txt(2120,1340,"48 481 observations  ·  224 pays et territoires",26,TEXT)
txt(2120,1375,"12 variables  ·  1750–2025  ·  Hors agrégats",25,MUTED)
# Sortie
panel((1460,1430,1900,1610),PURPLE,"Artefact autonome","dashboard.html",title_size=35)
txt(1490,1550,"assets/  ·  Plotly interactif",24,MUTED)

# Liaisons – les pointes indiquent le sens de circulation.
arrow([(500,624),(680,624)],GREEN)
label(590,556,"Question",GREEN,22)
arrow([(825,530),(825,418)],PURPLE,both=True)
label(825,454,"API locale",PURPLE,21)
arrow([(1140,530),(1140,418)],PURPLE,both=True)
label(1140,454,"État",PURPLE,21)
arrow([(1280,640),(1460,640)],BLUE,both=True)
label(1370,567,"Appels /\nretours",BLUE,21)
arrow([(1900,640),(2090,640)],BLUE,both=True)
label(1995,566,"stdio /\nJSON",BLUE,22)
arrow([(1280,802),(1368,802),(1368,1095),(1460,1095)],PURPLE,both=True)
label(1368,915,"Outil\nlocal",PURPLE,21)
arrow([(1900,1095),(1985,1095),(1985,844),(2090,844)],PURPLE,both=True,dashed=True)
label(1985,929,"Appels\nPython",PURPLE,22)
arrow([(2260,920),(2260,1050)],AMBER,both=True)
label(2260,964,"SQL / résultats",AMBER,21)
arrow([(2570,1150),(2440,1150)],AMBER)
label(2505,1105,"Lecture",AMBER,21)
arrow([(980,870),(980,1100)],GREEN)
label(980,960,"Résultats d’outils\n(ToolMessage)",GREEN,24)
arrow([(680,1230),(295,1230),(295,870)],GREEN)
label(482,1157,"Réponse\nformatée",GREEN,24)
arrow([(1680,1270),(1680,1430)],PURPLE)
label(1680,1332,"Export HTML",PURPLE,24)

# Note sur le deuxième mode de génération
d.rounded_rectangle((90,1430,1280,1610),radius=22,fill="#101A2A",outline=LINE,width=2)
txt(120,1455,"Mode dashboard manuel",27,GREEN,True)
txt(120,1500,"L’interface peut aussi appeler directement build_dashboard() dans viz.py.",26,TEXT)
txt(120,1543,"Le formatage des réponses exploite les retours d’outils et non des chiffres générés par le LLM.",23,MUTED)

# Légende et pied
d.line((90,1660,2910,1660),fill=LINE,width=2)
def legend(x,color,s,dashed=False):
    arrow([(x,1710),(x+62,1710)],color,dashed=dashed)
    txt(x+80,1710,s,23,MUTED,anchor="lm")
legend(90,GREEN,"Interface et restitution")
legend(720,BLUE,"Protocole MCP")
legend(1230,PURPLE,"Outil local / modèle")
legend(1850,PURPLE,"Appel direct Python",True)
legend(2450,AMBER,"Données / SQL")
txt(90,1758,"CarbonViz-AI  ·  Our World in Data / Global Carbon Budget  ·  Exécution locale",21,SLATE)
txt(2910,1758,"SCHÉMA D’ARCHITECTURE",21,SLATE,True,anchor="ra")

output = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("architecture.png")
output.parent.mkdir(parents=True,exist_ok=True)
img.save(output,optimize=True)
print(f"Schéma généré : {output} ({W} × {H} px)")
