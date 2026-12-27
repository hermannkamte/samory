"""Génère les maquettes statiques (données fictives) à partir des jetons HKA réels (hk-base.css)."""
I={'dl':'<path d="M12 3v12m0 0l-4-4m4 4l4-4M4 20h16"/>','pause':'<path d="M8 5v14M16 5v14"/>','play':'<path d="M7 4l13 8-13 8z"/>','x':'<path d="M6 6l12 12M18 6L6 18"/>','trash':'<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>','folder':'<path d="M3 6h6l2 2h10v11H3z"/>','plus':'<path d="M12 5v14M5 12h14"/>','clock':'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>','gauge':'<path d="M4 18a9 9 0 1116 0"/><path d="M12 18l4-6"/>','puzzle':'<path d="M9 4h4v3a2 2 0 104 0V4h3v6h-3a2 2 0 100 4h3v6H4V4z"/>','hist':'<path d="M4 12a8 8 0 108-8H8"/><path d="M8 4L4 8M12 8v4l3 2"/>','cog':'<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2"/>','net':'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>','search':'<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>','link':'<path d="M10 14a4 4 0 005 0l3-3a4 4 0 00-6-5l-1 1M14 10a4 4 0 00-5 0l-3 3a4 4 0 006 5l1-1"/>','eco':'<path d="M5 19c0-9 5-14 15-14 0 9-5 14-15 14zM5 19l8-8"/>','list':'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>'}
def ic(n,c=""): return f'<svg class="i {c}" viewBox="0 0 24 24">{I[n]}</svg>'
rows=[("Conférence_HK_Réseaux_2026.mp4","412,8 Mo","68","3,4 Mo/s","0:34","yt-dlp","Téléchargement","run",68),
("dataset-capteurs-douala.zip","1,92 Go","41","7,9 Mo/s","3:12","aria2","Téléchargement","run",41),
("ubuntu-26.04-desktop-amd64.iso","6,1 Go","12","11,2 Mo/s","8:05","aria2 · 16 conn.","Téléchargement","run",12),
("playlist « Cours d'analyse » — 14/32","1,1 Go","44","1,6 Mo/s","11:40","yt-dlp","Fusion FFmpeg","warn",44),
("rapport-annuel-2025.pdf","8,4 Mo","100","—","—","aria2","Terminé","ok",100),
("séminaire_日本語_été.mkv","730 Mo","23","—","—","yt-dlp","En pause","neutral",23),
("firmware-v7.bin","54 Mo","0","—","—","aria2","Programmé 02:00","neutral",0),
("backup-2026-12.tar.zst","3,4 Go","87","—","—","aria2","Erreur : serveur injoignable","bad",87)]
def pill(s,k): return f'<span class="pill {k}">{s}</span>'
def tr(r,sel=False):
    n,sz,p,sp,eta,eng,st,k,pp=r
    barc={'run':'acc','ok':'ok','warn':'warn','bad':'bad','neutral':''}[k]
    act = ic('pause') if k=='run' else (ic('play') if k in('neutral','bad') else ic('folder'))
    return f'<tr class="{"sel" if sel else ""}"><td class="name">{n}</td><td class="r">{sz}</td><td style="width:150px"><div style="display:flex;align-items:center;gap:8px"><div class="bar {barc}" style="flex:1"><i style="width:{pp}%"></i></div><span class="muted" style="width:34px;text-align:right">{p}%</span></div></td><td class="r">{sp}</td><td class="r">{eta}</td><td><span class="tag">{eng.upper()}</span></td><td>{pill(st,k)}</td><td class="r"><button class="rowbtn">{act}</button><button class="rowbtn">{ic("x")}</button></td></tr>'
TH='<tr><th>Nom</th><th class="r">Taille</th><th>Progression</th><th class="r">Vitesse</th><th class="r">Reste</th><th>Moteur</th><th>État</th><th></th></tr>'
NAV=[("dl","Téléchargements","5"),("hist","Historique",""),("net","Réseau",""),("gauge","Moteurs",""),("cog","Réglages",""),("puzzle","Extension","")]
def sidebar(head="Navigation"):
    nav=''.join(f'<button class="{"on" if i==0 else ""}">{ic(a)}<span>{n}</span>{f"<span class=cnt>{c}</span>" if c else ""}</button>' for i,(a,n,c) in enumerate(NAV))
    return f'''<aside class="side"><div class="brand"><div class="mark">SA</div><div><div class="brand-t">SAMORY</div><div class="brand-s">Download Controller</div></div></div><div class="nav-h">{head}</div><nav class="nav">{nav}</nav>
<div class="side-foot"><div class="live ok"><span class="dot"></span>Moteurs prêts</div><div class="side-meta">aria2 1.37.0 · yt-dlp 2026.12.12<br>FFmpeg 7.1 · deno 2.x<br>Local · aucune télémétrie</div><div class="theme"><button>Auto</button><button class="on">Clair</button><button>Sombre</button></div></div></aside>'''
def page(theme,variant,body,title):
    return f'<!doctype html><html lang="fr" data-theme="{theme}"><head><meta charset="utf-8"><title>{title}</title><link rel="stylesheet" href="hk-base.css"><link rel="stylesheet" href="proposal.css"></head><body class="{variant}"><div class="mock-note">Maquette — données fictives</div>{body}</body></html>'
def kpi(t,v,u,s,i): return f'<div class="card kpi"><div class="k-top">{ic(i)}{t}</div><div class="k-v">{v}<small>{u}</small></div><div class="k-s">{s}</div></div>'
def A(theme):
    k=''.join([kpi("Vitesse","22,1"," Mo/s","moyenne 18,4 Mo/s · pic 31","gauge"),kpi("Actifs / en file","3 / 2","","1 en pause · 1 erreur","list"),kpi("Volume du jour","4,7"," Go","reste 7,2 Go à télécharger","dl"),kpi("Plafond jour","47"," %","4,7 / 10 Go · mois 61 / 200 Go","net")])
    path="M0 70 C60 40 90 55 140 30 S230 50 280 28 S380 60 430 34 S540 20 600 40 S720 28 800 36"
    chart=f'<svg viewBox="0 0 800 90" preserveAspectRatio="none" style="width:100%;height:90px"><path d="{path} L800 90 L0 90Z" fill="var(--accent-soft)"/><path d="{path}" fill="none" stroke="var(--accent)" stroke-width="2"/></svg>'
    body=f'''<div class="app">{sidebar()}<main class="main"><div class="top"><div><h1>Téléchargements</h1><p>Collez un lien, un magnet ou un flux — SAMORY choisit le moteur.</p></div><div class="top-actions"><span class="stamp">{ic("net","s")} LOCAL · API 127.0.0.1</span><button class="btn">{ic("pause","s")}Pause file</button><button class="btn primary">{ic("plus","s")}Ajouter</button></div></div>
<div class="view"><div class="grid g-kpi" style="grid-template-columns:repeat(4,minmax(0,1fr))">{k}</div>
<div class="grid g-2-1"><div class="card"><div class="card-h"><h2>Débit en temps réel</h2><span class="sub">mesure réelle · 5 min</span></div><div class="card-b">{chart}</div></div>
<div class="card"><div class="card-h"><h2>Ajout rapide</h2></div><div class="card-b" style="display:flex;flex-direction:column;gap:10px"><div class="field">{ic("link","s")} https://…</div><div style="display:flex;gap:8px"><div class="field" style="flex:1">Auto — détecter le moteur</div><button class="btn primary">Télécharger</button></div><div class="muted" style="font-size:12px">Économie : <b>désactivée</b> · Limite : aucune</div></div></div></div>
<div class="card" style="flex:1;min-height:0"><div class="card-h"><h2>File</h2><div class="end"><span class="pill plain run">Tous 8</span><span class="pill plain neutral">Actifs 3</span><span class="pill plain neutral">Terminés 1</span></div></div><div class="card-b flush" style="overflow:auto"><table>{TH}{"".join(tr(r,i==1) for i,r in enumerate(rows))}</table></div></div></div></main></div>'''
    return page(theme,"A",body,"Proposition A")
def B(theme,variant="B"):
    spec=[('plus','Ajouter',1),('play','Reprendre',0),('pause','Pause',0),('x','Annuler',0),('sep','',0),('folder','Dossier',0),('trash','Effacer fin.',0),('sep','',0),('clock','Planifier',0),('eco','Économie',0),('gauge','Limite',0)]
    tb=''.join('<span class="vsep"></span>' if i=='sep' else f'<button class="tb {"p" if p else ""}">{ic(i)}<span>{l}</span></button>' for i,l,p in spec)
    seg=''.join(f'<i class="{"f" if i<26 else "a" if i<30 else ""}"></i>' for i in range(48))
    det=f'''<div class="detail"><div class="tabs"><button class="on">Détails</button><button>Connexions</button><button>Journal</button><button>Fichiers</button></div><div style="padding:12px 18px;display:grid;grid-template-columns:2fr 1fr 1fr;gap:18px;font-size:12.5px;overflow:hidden">
<div><div class="label">dataset-capteurs-douala.zip</div><div class="mono" style="margin:6px 0;color:var(--muted)">https://data.example.org/…/dataset-capteurs-douala.zip</div><div class="seg">{seg}</div><div class="muted" style="margin-top:6px">26 segments reçus · 4 en cours · 18 restants — aria2 · 16 connexions · reprise possible</div></div>
<div><div class="label">Transfert</div><div style="line-height:1.9">Reçu <b>786 Mo</b> / 1,92 Go<br>Vitesse <b>7,9 Mo/s</b> · moy. 6,8<br>Reste <b>3 min 12</b></div></div>
<div><div class="label">Enregistrement</div><div style="line-height:1.9">Downloads\\Samory<br>SHA-256 : <span class="ok-t">à vérifier</span><br>Démarré 14:02</div></div></div></div>'''
    body=f'''<div class="app">{sidebar("Catégories")}<main class="main" style="display:flex;flex-direction:column;height:100vh"><div class="toolbar">{tb}<div style="flex:1"></div><div class="field" style="flex:none;width:260px;height:32px">{ic("search","s")} Rechercher…</div></div>
<div style="display:flex;gap:8px;padding:10px 14px;background:var(--bg)"><div class="field">{ic("link","s")} Collez un lien, un magnet ou un flux (Ctrl+V)</div><button class="btn primary">Télécharger</button></div>
<div style="flex:1;min-height:0;overflow:auto;background:var(--surface);border-top:1px solid var(--line)"><table>{TH}{"".join(tr(r,i==1) for i,r in enumerate(rows))}</table></div>{det}
<div class="status"><span>● 3 actifs</span><span>↓ 22,1 Mo/s</span><span>Aujourd'hui 4,7 Go / 10 Go</span><span style="margin-left:auto">aria2 1.37.0 · yt-dlp 2026.12.12 · FFmpeg 7.1</span></div></main></div>'''
    return page(theme,variant,body,"Proposition "+variant[-1])
def C(theme):
    h=B(theme,"B C").replace('<div class="mark">SA</div>','<div class="mark">HK.</div>').replace('Download Controller','SAMORY / DOWNLOAD CONTROLLER')
    for i,(a,n,c) in enumerate(NAV): h=h.replace(f'<span>{n}</span>',f'<span>{i+1:02d}  {n}</span>',1)
    return h
def D(theme):
    """B (ergonomie IDM/FDM) + identité HKA : rail noir, bandeau de métriques compactes, barre d'outils, tableau, détail, barre d'état ; thèmes Auto/Clair/Sombre."""
    h=B(theme,"B D")
    mini=''.join(f'<div class="mini"><div class="k-top">{ic(i,"s")}{t}</div><div class="mv">{v}<small>{u}</small></div><div class="k-s">{s}</div></div>' for t,v,u,s,i in [("Vitesse","22,1"," Mo/s","moy. 18,4 · pic 31","gauge"),("Actifs / file","3 / 2","","1 pause · 1 erreur","list"),("Aujourd'hui","4,7"," Go","sur 10 Go · mois 61/200","net"),("Économie","Off","","profil normal · limite —","eco")])
    spark='<svg viewBox="0 0 300 46" preserveAspectRatio="none" style="width:100%;height:46px"><path d="M0 34 C30 20 45 28 70 14 S115 25 140 13 S190 30 215 17 S270 10 300 16 L300 46 L0 46Z" fill="var(--accent-soft)"/><path d="M0 34 C30 20 45 28 70 14 S115 25 140 13 S190 30 215 17 S270 10 300 16" fill="none" stroke="var(--accent)" stroke-width="1.6"/></svg>'
    strip=f'<div class="strip">{mini}<div class="mini spark"><div class="k-top">Débit · 5 min (mesuré)</div>{spark}</div></div>'
    h=h.replace('<div style="display:flex;gap:8px;padding:10px 14px;background:var(--bg)">',strip+'<div style="display:flex;gap:8px;padding:10px 14px;background:var(--bg)">',1)
    h=h.replace('<button>Auto</button><button class="on">Clair</button><button>Sombre</button>','<button class="on">Auto</button><button>Clair</button><button>Sombre</button>')
    h=h.replace('<span style="margin-left:auto">','<span style="margin-left:auto">Thème : Auto (suit Windows) · ')
    return h
for th in ("light","dark"):
    open(f"D-{th}.html","w").write(D(th))
for th in ("light","dark"):
    open(f"A-{th}.html","w").write(A(th)); open(f"B-{th}.html","w").write(B(th)); open(f"C-{th}.html","w").write(C(th))
