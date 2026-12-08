"""Release grouping without changing files, tags or legacy track identifiers."""
import hashlib,json,re
from pathlib import PurePosixPath

DISC=re.compile(r'^(?:cd|disc|disk|диск)[\s._-]*(\d+)(?:\s.*)?$',re.I)
DISC_ANY=re.compile(r'\b(?:cd|disc|disk|диск)[\s._-]*0*(\d{1,3})\b',re.I)
def album_key(value):return re.sub(r'[\W_]','',DISC_ANY.sub('',str(value)).casefold())
def edition_anchor(folder):
    p=PurePosixPath(folder)
    return str(p.parent) if DISC_ANY.search(p.name) else release_folder(folder)

VARIOUS={'various artists','various','va','v.a.','разные исполнители','сборник'}
def release_folder(folder):
    p=PurePosixPath(folder)
    while DISC.match(p.name):p=p.parent
    return str(p)

def enrich(tracks):
    buckets={}
    for t in tracks:
        if not t.get('disc'):
            match=DISC_ANY.search(str(t.get('original_tags',{}).get('album',t.get('album','')))) or DISC_ANY.search(PurePosixPath(t['folder']).name)
            if match:t['disc']=int(match[1])
        folder=release_folder(t['folder'])
        # Source and physical edition distinguish same-title releases. MBIDs can
        # unite discs, but do not merge a separate physical edition directory.
        key=(t.get('source_id','primary'),folder,t['album'].casefold(),t.get('musicbrainz_release',''))
        buckets.setdefault(key,[]).append(t)
    for key,items in buckets.items():
        artists={t['artist'].strip().casefold() for t in items}
        albumartists={t.get('albumartist','').strip() for t in items}-{''}
        explicit=any(t.get('compilation') or t.get('albumartist','').casefold() in VARIOUS for t in items)
        folder_va=bool(re.search(r'(?:^|[/ _-])(?:various artists|v\.?a\.?)(?:[/ _-]|$)',key[1],re.I))
        consistent=len(albumartists)==1 and next(iter(albumartists)).casefold() not in VARIOUS
        # Broken tags often repeat track artist in albumartist (HEART ROCK).
        folder_name=PurePosixPath(key[1]).name.casefold()
        album_name=items[0]['album'].casefold()
        album_folder=album_name!='без альбома' and len(album_name)>2 and album_key(album_name) in album_key(folder_name)
        compilation=explicit or folder_va or (len(artists)>1 and not consistent and album_folder)
        aa='Разные исполнители' if compilation else (next(iter(albumartists)) if consistent else items[0]['artist'])
        for t in items:
            chosen=aa if compilation or consistent or len(artists)==1 else (t.get('albumartist') or t['artist'])
            t['album_artist']=chosen;t['is_compilation']=compilation
            identity=[*key,chosen.casefold()]
            t['release_id']=hashlib.sha256(json.dumps(identity,ensure_ascii=False).encode()).hexdigest()[:32]
            t['release_folder']=key[1]
    return tracks
