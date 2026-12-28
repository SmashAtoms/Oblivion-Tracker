"""Classic character calculations v1. Only explicit named inputs are accepted."""
import re
from .contracts import Provider

rules={
    "magicka":("3240472",["intelligence","race bonus","sign bonus"],"Magicka","points"),
    "fatigue":("3127124",["endurance","strength","agility","willpower"],"Maximum Fatigue","points"),
    "armor":("3228404",["base","skill","condition"],"Armor rating","points"),
    "health":("3127124",["endurance"],"Health per level","points"),
    "weapon":("Atlas weapon v1",["base","strength","skill"],"Full-condition weapon estimate","points")
}


def compute(kind,v):
    if not all(0<=x<=100 for x in v):raise ValueError()
    if kind=="magicka":return 2*v[0]+v[1]+v[2],f"2 × {v[0]} + {v[1]} + {v[2]}"
    if kind=="fatigue":return sum(v)," + ".join(map(str,v))
    if kind=="health":return v[0]//10,f"Round down {v[0]} ÷ 10"
    x,y,z=v
    if kind=="armor":return x*(.35+.0065*y)*z/100,f"{x} × (0.35 + 0.0065 × {y}) × {z}%"
    if kind=="weapon":return x*(.075+y*.0005)*(1+z*.075),f"{x} × (0.075 + {y} × 0.0005) × (1 + {z} × 0.075)"
    raise ValueError()


def calculate(s,r):
    kind=s.query.split()[1]
    rev,names,label,unit=rules[kind]
    r.cite(kind,label,rev,"Local UESP" if kind!="weapon" else "Atlas · WEAPON_DAMAGE.md")
    values=[]
    for name in names:
        match=re.search(r"\b"+name+r" *[=:]? *(\d{1,3})(?![\d.])",s.query)
        if not match or int(match[1])>100:r.missing.append(name)
        else:values.append(int(match[1]))
    if r.missing:
        r.answer="Enter whole numbers from 0 to 100 for "+", ".join(r.missing)+". Include zero for any absent bonuses."
        r.suggestions=["Calculate "+kind+" "+" ".join(n+" 0" for n in names)]
        return
    value,step=compute(kind,values)
    r.answer=label+f" · {value:.2f} {unit} before other effects."
    if kind=="armor":r.answer+=" This is one piece. Combined physical protection caps at 85%."
    if kind=="weapon":r.answer+=" Target defenses and current Fatigue are excluded."
    r.steps=[step+" = "+f"{value:.2f} (displayed to two decimals)"]
    r.fact(label,value,unit,kind!="weapon")


attributes=Provider("attributes","Explicit Classic attribute inputs",
    lambda q:len(q.split())>1 and q.split()[0]=="calculate" and q.split()[1] in rules,calculate)
