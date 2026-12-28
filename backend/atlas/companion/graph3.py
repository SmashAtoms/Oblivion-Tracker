"""Immutable, snapshot-bound knowledge sidecar. No catalog or tracking writes."""
from contextlib import closing,contextmanager
from pathlib import Path
from functools import lru_cache
import json,os,sqlite3,uuid,re
from .. import routes,fieldbook
from ..config import PROJECT,sha
from .knowledge import norm,source,guides
from .store import folder

VERSION="0.3.0-pre"
TERMS=Path(__file__).with_name("terms3.json")
terms=json.loads(TERMS.read_text(encoding="utf8"))["entries"]
HOME=PROJECT/".local"/"ai-knowledge"
DISC={"hints":0,"guided":1,"full":2}


alias_map={alias.lower():row["title"] for row in terms for alias in row["aliases"]}
alias_pattern=re.compile(r"\b(?:"+"|".join(re.escape(x) for x in sorted(alias_map,key=len,reverse=True))+r")\b",re.I)


def canonical(text):
    """Rewrite only known spans outside quotation marks. Keep negation and IDs."""
    def sub(part):
        if ":" in part:return part
        return alias_pattern.sub(lambda m:alias_map[m[0].lower()],part)
    return "".join(x if i%2 else sub(x) for i,x in enumerate(re.split(r'("[^"]*"|“[^”]*”)',text)))


def connect(p):
    db=sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    db.row_factory=sqlite3.Row
    return db


@lru_cache(maxsize=4)
def check(name,stamp,size):
    ptr=json.loads((HOME/"current.json").read_text())
    path=HOME/ptr['file']
    if path.resolve().parent!=HOME.resolve() or sha(path)!=ptr["sha256"]:raise ValueError("Index generation mismatch")
    return path


@contextmanager
def graph(snapshot):
    ptr=HOME/"current.json"
    stat=ptr.stat()
    with closing(connect(check(str(ptr),stat.st_mtime_ns,stat.st_size))) as db:
        if db.execute("select snapshot from meta").fetchone()[0]!=snapshot:raise ValueError("Different snapshot")
        yield db


def truth(condition,values):
    if not condition:return True
    k,op,n=condition.split()
    value=values.get(k)
    if value is None:return None
    return value>=int(n) if op==">=" else value==int(n)


def walk(db,key,relations,level,values,depth=1):
    queue=[(key,())]
    seen={key}
    while queue:
        src,path=queue.pop(0)
        for e in db.execute("select * from edges where src=? and disclosure<=? order by rowid",(src,level)):
            if e["rel"] not in relations or e["dst"] in seen:continue
            status=truth(e["condition"],values)
            if status is False:continue
            seen.add(e["dst"])
            chain=path+(e,)
            yield chain,status
            if status and len(chain)<min(depth,2):queue.append((e['dst'],chain))


def rank(db,text,level=0,kind="",aliases=True,expand=True):
    q="select id from nodes where disclosure<=? and (kind=? or ?='') and "
    args=(level,kind,kind)
    exact=db.execute(q+"id=? collate nocase",args+(text,)).fetchone()
    if exact:return [exact[0]]
    phrase=canonical(text) if aliases else text
    title=norm(phrase)
    result=[x[0] for x in db.execute(q+"normalized=?",args+(title,))]
    words=[x for x in title.split() if len(x)>2 and x not in "the can what where who for how get with why find from does about are this that buy instead".split()][:12]
    if words:
        expr=" OR ".join('"'+x+'"*' for x in words)
        rows=db.execute("""select n.id from words w join nodes n on n.rowid=w.rowid
            where words match ? and n.disclosure<=? and (n.kind=? or ?='')
            order by bm25(words,12,7,1),n.id limit 20""",(expr,level,kind,kind))
        result.extend(x[0] for x in rows)
    if not result and 5<=len(title)<=60:
        import difflib
        names=[x[0] for x in db.execute("select distinct normalized from nodes where disclosure<=? and normalized like ? and length(normalized) between ? and ?",(level,title[:1]+"%",max(1,len(title)-3),len(title)+3))]
        for hit in difflib.get_close_matches(title,names,n=3,cutoff=.81):
            result.extend(x[0] for x in db.execute(q+"normalized=?",args+(hit,)))
    if result and expand:
        # An embedded complete title outranks isolated body keywords.
        scores={x[0]:len(x[1]) for x in db.execute("select id,normalized from nodes where id in ("+",".join("?" for _ in result[:20])+")",result[:20]) if " "+x[1]+" " in " "+title+" "}
        result.sort(key=lambda x:-scores.get(x,0))
        rels={"sold_by"} if re.search("buy|sell|merchant",text,re.I) else {"requires","trainer","entrance"}
        extra=[chain[-1]['dst'] for chain,_ in walk(db,result[0],rels,level,{},2)]
        if not kind and re.search("works at|runs the|shopkeeper",text,re.I):
            result[:0]=[x[0] for x in db.execute("select src from edges where dst=? and rel='entrance' and disclosure<=? limit 3",(result[0],level))]
        if not kind:result[1:1]=extra[:3]
    return list(dict.fromkeys(result))[:20]


def build(research,recheck,home=HOME):
    from hashlib import sha256
    assert os.getenv("ATLAS_TEST_MODE")=="1"
    snap=routes.snap()
    def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
    audit=read(research/"audit.json")
    manifest=read(snap/"source-manifest.json")
    probe=json.loads(recheck.read_text(encoding="utf-8-sig").splitlines()[-1])
    if audit["catalog"]!=snap.name or read(research/"probe.json")!=probe:raise ValueError("Audit drift")
    index=folder()/"index.sqlite"
    for f in [index,snap/"catalog.sqlite",snap/"raw.sqlite"]:
        if sha(f)!=probe["hashes"][f.name]:raise ValueError("Source hash mismatch")
    home.mkdir(exist_ok=True,parents=True)
    dest=home/("knowledge-"+uuid.uuid4().hex+".sqlite")
    plugins=set(manifest["load_order"])
    with closing(sqlite3.connect(dest)) as db,closing(connect(index)) as legacy,closing(connect(snap/"raw.sqlite")) as raw:
        db.executescript("""
        PRAGMA foreign_keys=ON;
        create table meta(snapshot,version,plugins);
        create table nodes(id text primary key,kind,title,normalized,source,plugin,disclosure integer);
        create index names on nodes(normalized,kind);
        create virtual table words using fts5(title,aliases,body);
        create table refs(id text primary key,revision,locator,hash,rights);
        create table edges(src references nodes(id),rel,dst references nodes(id),ref references refs(id),disclosure integer,condition,primary key(src,rel,dst));
        create index incoming on edges(dst,rel);
        create table placements(id text primary key,cell,item,flags,enable_parent,count);
        """)
        db.execute("insert into meta values(?,?,?)",(snap.name,VERSION,json.dumps(sorted(plugins))))
        for key,(rev,date,h,_) in audit["wiki"].items():
            db.execute("insert into refs values(?,?,?,?,?)",(key.removeprefix("Oblivion:"),rev,key,h,"UESP contributors • CC BY-SA 2.5"))
        for row in read(research/"sources.json"):
            if re.fullmatch("P[0-9]+b?",row["id"]):
                db.execute("insert into refs values(?,?,?,?,?)",(row["id"],"GOTY",row["title"],None,"private locator only"))
        db.execute("insert into refs values(?,?,?,?,?)",("Atlas",snap.name,"Winning definitions",probe["hashes"]["catalog.sqlite"],"local use only"))
        placed=read(research/"placements.json")
        if placed["esm"]!=manifest["files"][0]["sha256"]:raise ValueError("Wrong master")
        db.executemany("insert into placements values(?,?,?,?,?,?)",placed["matches"])
        winning=dict(raw.execute("select form,plugin from raw join winners using(id) where sig in ('QUST','NPC_','CREA','SPEL','WEAP','REFR','INGR','MISC','BOOK','ALCH','ARMO','CLOT','SLGM','AMMO','APPA','KEYM','LIGH','SGST')"))
        byname={}
        def add(i,k,title,aliases="",body="",src="Atlas",level=0):
            plugin=winning.get(i.removeprefix('journal:').removeprefix('family:'),"")
            if plugin and plugin.lower() not in plugins:return
            labels=[alias for a in terms if a['kind']==k and a["title"]==title for alias in a["aliases"]]
            cur=db.execute("insert or ignore into nodes values (?,?,?,?,?,?,?)",(i,k,title,norm(title),src,plugin,level))
            if not cur.rowcount:return
            db.execute("insert into words(rowid,title,aliases,body) values(?,?,?,?)",(cur.lastrowid,title,aliases+" "+" ".join(labels),body))
            byname.setdefault((k,title),[]).append(i)
        def get(k,title):
            ids=byname.get((k,title),[])
            if len(ids)==1:return ids[0]
        for i,name,k,words,rawdoc in legacy.execute("select * from docs where kind!='pack'"):
            obj=json.loads(rawdoc)
            body=" ".join(str(obj.get(x,"")) for x in ("category","city","world"))
            if k=="people":body+=" "+" ".join(obj.get("services",[]))
            add(i,k,name,words,body,level=2 if name in ("Azura's Star","Chillrend","The Collector","Gutted Mine") else 0)
        for x in source(snap.name,"creatures")["creatures"]:
            if x.get("actor") and x["actor"].get("id"):
                add(x["actor"]["id"],"creatures",x["name"],x["family"],x["group"],x["checksum"])
        for x in fieldbook.spells():
            if x.get("kind")=="Spell" and x.get("playerSource"):
                add(x["id"],"spells",x["name"],x.get("school") or ""," ".join(x.get("vendors",[])))
        add("skill:conjuration","skill","Conjuration")
        def edge(a,rel,b,ref="Atlas",level=0,condition=""):
            if a and b and all(db.execute("select 1 from nodes where id=?",(k,)).fetchone() for k in (a,b)):db.execute("insert or ignore into edges values(?,?,?,?,?,?)",(a,rel,b,ref,level,condition))
        for i,p in guides(snap.name).items():
            for service in p.get("services",[]):
                if service.startswith("Trains Conjuration"):edge("skill:conjuration","trainer",i,"Trainers")
            for link in p.get("quests",[]):
                if db.execute("select 1 from nodes where id=?",(link['id'],)).fetchone():edge(i,"associated",link['id'],level=2)
            site=p.get("site")
            if site and p.get('city'):
                doors=[d for d in source(snap.name,'doors')['places'].values() if d.get('pair') and d.get("world")=="Cyrodiil" and d["city"]==p["city"].split(",")[0] and norm(d["name"]).removeprefix("the ")==norm(site).removeprefix("the ")]
                if len(doors)==1:edge(i,"entrance",doors[0]["id"])
        for x in fieldbook.spells():
            if get("spells",x["name"])==x["id"]:
                for vendor in x.get("vendors",[]):edge(x["id"],"sold_by",get("people",vendor))
        quest=lambda n:get("quests",n)
        actor=lambda n:get("people",n)
        item=lambda n:get("items",n)
        dust=item("Glow Dust")
        edge(quest("Azura"),"requires",dust,"Azura",1,"level >= 2")
        edge(quest("Azura"),"giver",actor("Mels Maryon"),"Azura",1)
        edge(quest("Azura"),"destination",get("locations","Gutted Mine"),"Azura",2)
        edge(quest("Azura"),"reward",item("Azura's Star"),"Azura",2)
        for vendor in ("Ogier Georick","Claudette Perrick","Calindil"):
            edge(dust,"sold_by",actor(vendor),"Glow Dust",1,"Mercantile >= 50" if vendor=="Calindil" else "")
        edge(quest("Independent Thievery"),"fence",actor("Ongar the World-Weary"),"Independent Thievery",1)
        edge(quest("Independent Thievery"),"report",actor("Armand Christophe"),"Independent Thievery",1,"fenced >= 50")
        edge(quest("Fingers of the Mountain"),"recipient",actor("Teekeeus"),"Fingers of the Mountain",1)
        edge(quest("Frostcrag Spire"),"destination",get("locations","Frostcrag Spire"),"Frostcrag Spire",1,"tower == 1")
        edge(actor("Alberic Litte"),"referral",actor("Olyn Seran"),"Conjuration Training",1,"rank >= 70")
        edge(actor("Olyn Seran"),"demonstrate",get("spells","Summon Faded Wraith"),"Conjuration Training",1)
        edge(get("locations","Vilverin"),"contains","classic:oblivion.esm:02AB48","Vilverin",2)
        edge("classic:oblivion.esm:02AB48","objective",quest("The Collector"),"The Collector",2)
        edge(quest("The Collector"),"giver",actor("Umbacano"),"The Collector",2)
        edge(quest("The Killing Field"),"reward",item("Chillrend"),"The Killing Field",2,"survivors == 2")
        db.commit()
        counts=dict(db.execute("select kind,count(*) from nodes group by kind"))
        edges=dict(db.execute("select rel,count(*) from edges group by rel"))
        if db.execute("pragma foreign_key_check").fetchall() or db.execute("pragma integrity_check").fetchone()[0]!="ok":raise ValueError("Integrity")
        if not all([counts.get("creatures"),counts.get("spells"),edges.get("reward")==2,edges.get("requires"),edges.get("entrance")]):raise ValueError((counts,edges))
        print(counts,edges)
        print(list(db.execute("select src,rel,dst from edges where src in (?,?)",(dust,actor("Ogier Georick")))))
    current=home/"current.json"
    record=dict(file=dest.name,sha256=sha(dest),snapshot=snap.name,edition="classic",version=VERSION,
        build=manifest["build"],load_order=manifest["load_order"],terms=sha(TERMS),importer=manifest["files"][0]["parser"],
        coverage=counts,edges=edges,inputs=probe["hashes"],rights="Local game definitions. CC BY-SA 2.5 UESP. Private Prima locators.",
        exclusions=["non-player spells","unmatched creature definitions","unreviewed packs"],conflicts=["Vilverin scope","Frost Atronach level"])
    def point(name,data):
        tmp=home/(uuid.uuid4().hex+".tmp")
        tmp.write_text(json.dumps(data,indent=2))
        os.replace(tmp,home/name)
    point("previous.json",read(current) if current.exists() else {"version":"Phase 2","file":None})
    point("current.json",record)


if __name__=="__main__":
    import sys
    d=Path(sys.argv[1])
    build(d/"research",d/"recheck.txt")
