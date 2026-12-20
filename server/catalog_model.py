"""Persistent catalog identities and reversible, administrator-approved decisions.

Source credits never split on punctuation. A joint recording needs an explicit
credit decision; merges never rewrite source metadata or track identifiers.
"""
import copy,difflib,hashlib,json,re,secrets,threading,time,unicodedata
from pathlib import Path
from sonic import write_private
from releases import edition_anchor,album_key

def ident(kind,value):return hashlib.sha256((kind+'\0'+value).encode()).hexdigest()[:32]
def norm(s):return ' '.join(unicodedata.normalize('NFKC',str(s)).casefold().split())
def candidate_key(s):
    s=unicodedata.normalize('NFKD',norm(s));s=''.join(c for c in s if not unicodedata.combining(c));s=re.sub(r',?\s+the$','',s);s=re.sub(r'^the\s+','',s)
    s=s.replace('&',' and ');return re.sub(r'[^\w]','',s)
def valid_mbid(s):return isinstance(s,str) and bool(re.fullmatch(r'[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}',s))

class CatalogModel:
    def __init__(self,lib,path):
        self.lib=lib;self.path=Path(path);self.lock=threading.RLock();self.tracks=[];self.entities={'artists':[],'releases':[]};self.revision=0;self.preview_cache=None
        self.data:dict
        try:self.data=json.loads(self.path.read_text())
        except FileNotFoundError:self.data={'version':1,'artists':{},'releases':{},'operations':[],'tracks':{}}
        from catalog_services import CatalogServices
        self.data['library_root']=str(self.lib.root) if hasattr(self.lib,'root') else None
        self.services=CatalogServices(self.path.parent/'catalog-services',background=False)
    def save(self):write_private(self.path,self.data)
    def artist(self,name,mbids=None):
        name=str(name or '').strip();valid=list(dict.fromkeys(m for m in mbids or [] if valid_mbid(m)))
        key=ident('missing-artist','') if not name else (ident('artist-mbid',valid[0]) if len(valid)==1 else ident('artist',name))
        entity=self.data['artists'].setdefault(key,{'id':key,'name':name,'aliases':[name],'mbids':[]})
        if name not in entity['aliases']:entity['aliases'].append(name)
        for mbid in valid if len(valid)==1 else []:
            if valid_mbid(mbid) and mbid not in entity['mbids']:entity['mbids'].append(mbid)
        return key
    def maps(self):
        maps={kind:{k:k for k in self.data[kind]} for kind in ('artists','releases')};names={};credits={};mbids={};blocked={'artists':set(),'releases':set()}
        def root(kind,key):
            while maps[kind].get(key,key)!=key:key=maps[kind][key]
            return key
        for op in self.data['operations']:
            if not op.get('active',True):continue
            kind=op.get('kind','artists');action=op['action']
            if action=='merge':
                target=root(kind,op['target'])
                for key in op['members']:maps[kind][root(kind,key)]=target
                if op.get('name'):names[(kind,target)]=op['name']
            elif action=='rename':names[(kind,root(kind,op['target']))]=op['name']
            elif action=='keep':
                for i,x in enumerate(op['members']):
                    for y in op['members'][i+1:]:blocked[kind].add(tuple(sorted((x,y))))
            elif action=='credit':
                for tid in op['tracks']:credits[tid]=op['participants']
            elif action=='confirm_release':mbids[root('releases',op['target'])]=op['mbid']
        # Confirmed same-edition merges also cover a later imported CD/file;
        # undoing the operation removes this inferred link without losing IDs.
        for op in self.data['operations']:
            if not op.get('active',True) or op['action']!='merge' or op.get('kind')!='releases':continue
            records=[self.data['releases'][key] for key in op['members']]
            signatures={(r.get('source_id'),r.get('edition_anchor'),r.get('album_key')) for r in records}
            if len(signatures)!=1 or not next(iter(signatures))[1]:continue
            signature=next(iter(signatures))
            for key,r in self.data['releases'].items():
                if r.get('created',0)<=op['created'] or key in op['members'] or (r.get('source_id'),r.get('edition_anchor'),r.get('album_key'))!=signature:continue
                if any(tuple(sorted((key,member))) in blocked['releases'] for member in op['members']):continue
                maps['releases'][root('releases',key)]=root('releases',op['target'])
        resolved={kind:{k:root(kind,k) for k in maps[kind]} for kind in maps}
        return resolved,names,credits,mbids,blocked
    def decorate(self,tracks):
        with self.lock:
            known_members={tid:rid for rid,r in self.data['releases'].items() for tid in r.get('tracks',[])}
            compilation_groups={}
            for r in self.data['releases'].values():r['active_tracks']=[]
            for t in tracks:
                raw=t.get('raw_tags') if isinstance(t.get('raw_tags'),dict) else {'artist':t.get('artist',''),'album':t.get('album',''),'album_artist':t.get('albumartist','')}
                t['original_tags']=copy.deepcopy(raw)
                if not t.get('year'):t['year']=str(raw.get('date',raw.get('year','')))[:4]
                aid=self.artist(t['artist'],t.get('artist_mbids',[]))
                aa_name=t.get('album_artist') or t.get('albumartist') or t['artist']
                aa_mbids=[m.strip() for m in re.split(r'[;/]',raw.get('musicbrainz_albumartistid','')) if m.strip()] if not t.get('is_compilation') else []
                aaid=aid if norm(aa_name)==norm(t['artist']) and not aa_mbids else self.artist(aa_name,aa_mbids)
                legacy=t['release_id'];rid=legacy if legacy in self.data['releases'] else known_members.get(t['id'],legacy)
                if t.get('is_compilation') and not t.get('albumartist') and not t.get('musicbrainz_release'):
                    compilation_groups.setdefault(legacy,set()).add(rid)
                release=self.data['releases'].setdefault(rid,{'id':rid,'name':t['album'],'aliases':[t['album']],'tracks':[],'active_tracks':[],'mbids':[],'created':time.time(),'source_id':t.get('source_id','primary'),'folder':t.get('release_folder',t['folder']),'album_artist':aaid})
                if t['id'] not in release['tracks']:release['tracks'].append(t['id'])
                release['active_tracks'].append(t['id'])
                release.update(edition_anchor=edition_anchor(t['folder']),album_key=album_key(raw.get('album',t['album'])))
                if t['album'] not in release['aliases']:release['aliases'].append(t['album'])
                if valid_mbid(t.get('musicbrainz_release')) and t['musicbrainz_release'] not in release['mbids']:release['mbids'].append(t['musicbrainz_release'])
                self.data['tracks'][t['id']]={'artist':aid,'album_artist':aaid,'release':rid,'original_tags':raw,'folder':t['folder'],'title':t['title'],'year':t.get('year',''),'disc':t.get('disc',0)}
            # Correct old split compilation cards only when scanner now finds one
            # release in the same physical folder. Preserve any user's decision,
            # including an explicitly undone previous automatic correction.
            for stable,members in compilation_groups.items():
                if len(members)<2:continue
                prior=[op for op in self.data['operations'] if op.get('kind')=='releases' and set(op.get('members',[])) & members]
                if prior:continue
                target=sorted(members)[0];self.record({'action':'merge','kind':'releases','members':sorted(members),'target':target,'name':self.data['releases'][target]['name'],'reason':'compilation metadata, shared folder and album'},'system:compilation-fix')
            maps,names,credits,confirmed,_=self.maps();artists={};releases={} 
            for t in tracks:
                relation=self.data['tracks'][t['id']];rid=maps['releases'][relation['release']]
                source_ids=credits.get(t['id'],[relation['artist']]);aids=list(dict.fromkeys(maps['artists'].get(a,a) for a in source_ids));aaid=maps['artists'][relation['album_artist']]
                t.update(artist_ids=aids,album_artist_ids=[aaid],base_release_id=relation['release'],release_id=rid,credit_confirmed=t['id'] in credits,artist_credit=t.get('original_tags',{}).get('artist',t['artist']))
                for aid in set(aids+[aaid]):
                    e=self.data['artists'][aid];aliases=sorted({a for source,target in maps['artists'].items() if target==aid for a in self.data['artists'][source]['aliases']})
                    entity=artists.setdefault(aid,{'id':aid,'name':names.get(('artists',aid),e['name']),'aliases':aliases,'track_ids':[],'album_track_ids':[],'release_ids':[]})
                    if aid in aids:entity['track_ids'].append(t['id'])
                    if aid==aaid:entity['album_track_ids'].append(t['id'])
                    if rid not in entity['release_ids']:entity['release_ids'].append(rid)
                t['artist']=' feat. '.join(artists[a]['name'] for a in aids);t['artist_aliases']=list(dict.fromkeys([t['artist_credit'],*(alias for a in aids for alias in artists[a]['aliases'])]))
                t['album_artist']=artists[aaid]['name']
                record=self.data['releases'][rid]
                release=releases.setdefault(rid,{'id':rid,'name':names.get(('releases',rid),record['name']),'aliases':sorted({a for source,target in maps['releases'].items() if target==rid for a in self.data['releases'][source]['aliases']}),'album_artist_ids':[aaid],'album_artist':t['album_artist'],'track_ids':[],'discs':{},'confirmed_mbid':confirmed.get(rid) or (record['mbids'][0] if len(record['mbids'])==1 else None),'folders':[]})
                release['track_ids'].append(t['id']);release['discs'].setdefault(str(t.get('disc') or 1),[]).append(t['id'])
                if t['folder'] not in release['folders']:release['folders'].append(t['folder'])
                # A persisted v3 release may still hold its generated folder label.
                if not t['album'] and rid==relation['release'] and ('releases',rid) not in names and not any(op.get('target')==rid for op in self.data.get('operations',[]) if isinstance(op,dict)):
                    release['name']=''
                t['album']=release['name'];t['confirmed_musicbrainz_release']=release['confirmed_mbid']
            labels={}
            titles={}
            for op in self.data['operations']:
                if not op.get('active',True):continue
                if op['action']=='folder-label':labels[op['target']]=op['name']
                if op['action']=='track-label':titles[op['target']]=op['name']
            for t in tracks:
                if t['id'] in titles:t['title']=titles[t['id']]
            self.tracks=copy.deepcopy(tracks)
            self.entities={'artists':list(artists.values()),'releases':list(releases.values()),'folder_labels':labels}
            self.revision+=1;self.preview_cache=None;self.save()
        return tracks
    def snapshot(self):
        # Published entity snapshots are replaced atomically, never mutated.
        # Slow review matching must not block catalog/playback requests.
        return copy.deepcopy(self.entities)
    def context(self,kind,key):
        if kind=='artists':
            rows=[self.data['tracks'][t['id']] for t in self.tracks if key in t['artist_ids'] or key in t['album_artist_ids']]
        else:rows=[self.data['tracks'][t['id']] for t in self.tracks if t['release_id']==key]
        return {'tracks':len(rows),'titles':{candidate_key(r['title']) for r in rows},'albums':{norm(r['original_tags'].get('album','')) for r in rows}-{''},'years':{r['year'] for r in rows}-{''},'folders':{edition_anchor(r['folder']) for r in rows},'discs':{r['disc'] for r in rows}}
    def preview(self):
        with self.lock:
            if self.preview_cache:
                return copy.deepcopy(self.preview_cache)
            maps,_,credits,_,blocked=self.maps();groups=[]
            for kind in ('artists','releases'):
                entities=self.entities[kind];contexts={e['id']:self.context(kind,e['id']) for e in entities};edges=[]
                # Normalize once per card, not once for every pair in the library.
                normalize=album_key if kind=='releases' else candidate_key
                keys={e['id']:normalize(e['name']) for e in entities}
                for i,a in enumerate(entities):
                    ka=keys[a['id']]
                    if not ka:continue
                    for b in entities[i+1:]:
                        kb=keys[b['id']]
                        if not kb or ka[0]!=kb[0] or abs(len(ka)-len(kb))>max(4,len(ka)*.3):continue
                        ratio=difflib.SequenceMatcher(None,ka,kb).ratio()
                        if ratio<.82:continue
                        source_a=[k for k,v in maps[kind].items() if v==a['id']];source_b=[k for k,v in maps[kind].items() if v==b['id']]
                        if any(tuple(sorted((x,y))) in blocked[kind] for x in source_a for y in source_b):continue
                        ca,cb=contexts[a['id']],contexts[b['id']];reasons=[]
                        if ka==kb:reasons.append('Совпадает нормализованное написание; пунктуация/пробелы требуют проверки')
                        else:reasons.append('Похожее имя: '+str(round(ratio*100))+'%; одной опечатки недостаточно')
                        same_titles=bool(ca['titles']&cb['titles']);same_albums=bool(ca['albums']&cb['albums']);same_folder=bool(ca['folders']&cb['folders'])
                        if same_titles:reasons.append('Есть совпадающие названия треков')
                        if same_albums:reasons.append('Есть общий альбом/сборник; это не доказательство одного исполнителя')
                        if same_folder:reasons.append('Общая папка релиза')
                        if ca['years']&cb['years']:reasons.append('Есть общий год')
                        ma={m for k in source_a for m in self.data[kind][k]['mbids']};mb={m for k in source_b for m in self.data[kind][k]['mbids']}
                        same_mbid=bool(ma&mb)
                        if same_mbid:reasons.append('Одинаковый MusicBrainz ID')
                        conflicting_mbids=bool(ma and mb and ma.isdisjoint(mb))
                        if conflicting_mbids:reasons.append('Разные MusicBrainz ID: автоматическое объединение запрещено')
                        obvious=kind=='artists' and not conflicting_mbids and (same_mbid or norm(a['name'])==norm(b['name']) and (same_titles or same_albums or same_folder))
                        if kind=='releases':
                            reasons.append('Физические издания сохраняются отдельно до подтверждения')
                            if same_folder and ka==kb:reasons.append('Общая папка издания и одинаковое название без номера диска')
                            if not (same_titles or same_albums or same_folder and ka==kb):continue
                        edges.append((a['id'],b['id'],obvious,reasons))
                components=[]
                for x,y,safe,reasons in edges:
                    linked=[c for c in components if x in c['members'] or y in c['members']]
                    merged={'members':{x,y},'safe':safe,'reasons':set(reasons)}
                    for c in linked:merged['members'].update(c['members']);merged['safe'] &= c['safe'];merged['reasons'].update(c['reasons']);components.remove(c)
                    components.append(merged)
                for c in components:
                    # A keep decision also blocks transitive paths through a third artist.
                    originals=[key for key,target in maps[kind].items() if target in c['members']]
                    conflict=any(tuple(sorted((a,b))) in blocked[kind] for i,a in enumerate(originals) for b in originals[i+1:])
                    if conflict:c['safe']=False;c['reasons'].add('Есть решение оставить часть карточек раздельно')
                    members=sorted(c['members']);data=[next(e for e in entities if e['id']==mid) for mid in members]
                    target=max(data,key=lambda e:len(e['track_ids']))
                    groups.append({'id':ident(kind,'|'.join(members)),'kind':kind,'members':[{'id':e['id'],'name':e['name'],'aliases':e['aliases'],'tracks':len(e['track_ids']),'examples':[{'title':t['title'],'album':t['album'],'year':t.get('year',''),'disc':t.get('disc',0),'original_artist':t.get('artist_credit','')} for t in self.tracks if (e['id'] in t['artist_ids'] if kind=='artists' else e['id']==t['release_id'])][:3]} for e in data],'target':target['id'],'suggested_name':target['name'],'safe':bool(c['safe']),'reasons':sorted(c['reasons']),'affected_tracks':len({t['id'] for t in self.tracks if (bool(set(t['artist_ids'])&set(members)) if kind=='artists' else t['release_id'] in members)})})
            joint=[]
            for t in self.tracks:
                if t['id'] in credits:continue
                raw=t.get('artist_credit','');parts=re.split(r'\s+(?:feat\.?|ft\.?|featuring)\s+',raw,flags=re.I)
                if len(parts)==2 and all(parts):joint.append({'track':t['id'],'title':t['title'],'credit':raw,'suggested_participants':parts,'reason':'Явная связка feat/ft; требуется подтверждение администратора'})
            stats={'tracks':len(self.tracks),'artist_cards':len(self.entities['artists']),'performer_cards':sum(bool(a['track_ids']) for a in self.entities['artists']),'release_cards':len(self.entities['releases']),'proposed_release_reduction':sum(len(g['members'])-1 for g in groups if g['kind']=='releases'),'proposed_artist_reduction':sum(len(g['members'])-1 for g in groups if g['kind']=='artists'),'obvious_groups':sum(g['safe'] for g in groups),'review_groups':sum(not g['safe'] for g in groups)}
            self.preview_cache={'stats':stats,'groups':groups,'joint':joint,'operations':copy.deepcopy(self.data['operations']),'ai':{'enabled':False,'allow_requests':False}};return copy.deepcopy(self.preview_cache)
    def group(self,key):
        g=next((g for g in self.preview()['groups'] if g['id']==key),None)
        if not g:raise ValueError('Группа изменилась; обновите предварительный отчёт')
        return g
    def record(self,op,actor):
        op.update(id=secrets.token_hex(16),active=True,created=time.time(),actor=actor);self.data['operations'].append(op)
    def action(self,body,actor):
        op=body.get('action')
        if op=='lookup-release':
            release=next((r for r in self.snapshot()['releases'] if r['id']==body.get('id')),None)
            if not release:raise ValueError('Релиз не найден')
            tracks=[t for t in self.tracks if t['release_id']==release['id']]
            return self.services.lookup({'id':ident('release-lookup',release['id']),'kind':'releases','members':[{'name':release['name'],'aliases':release['aliases'],'examples':[{'title':t['title'],'year':t.get('year',''),'disc':t.get('disc',0)} for t in tracks[:100]],'album_artist':release['album_artist']}],'reasons':['Релиз проверяется до выбора интернет-обложки']})
        if op=='lookup':return self.services.lookup(self.group(body.get('group')))
        if op=='advice':return self.services.advice(self.group(body.get('group')))
        if op=='ai-config':
            result=self.services.configure_ai(body)
            with self.lock:self.preview_cache=None
            return result
        with self.lock:
            if op in ('merge','keep'):
                g=self.group(body.get('group'));members=[m['id'] for m in g['members']];kind=g['kind'];target=body.get('target',g['target'])
                if target not in members:raise ValueError('Целевая карточка не входит в группу')
                name=body.get('name',g['suggested_name'])
                if not isinstance(name,str) or not name.strip() or len(name)>200:raise ValueError('Введите имя до 200 символов')
                if op=='merge':
                    maps,_,_,_,blocked=self.maps();originals=[k for k,v in maps[kind].items() if v in members]
                    if any(tuple(sorted((x,y))) in blocked[kind] for i,x in enumerate(originals) for y in originals[i+1:]):raise ValueError('Сначала отмените решение оставить карточки раздельно')
                self.record({'action':op,'kind':kind,'members':members,'target':target,'name':name.strip()},actor)
            elif op=='batch':
                groups=[g for g in self.preview()['groups'] if g['safe']]
                for g in groups:self.record({'action':'merge','kind':g['kind'],'members':[m['id'] for m in g['members']],'target':g['target'],'name':g['suggested_name']},actor)
            elif op=='undo':
                record=next((r for r in self.data['operations'] if r['id']==body.get('id') and r.get('active',True)),None)
                if not record:raise ValueError('Активное решение не найдено')
                record['active']=False;record['undone_at']=time.time();record['undone_by']=actor
            elif op=='credit':
                tids=body.get('tracks');names=body.get('participants')
                if not isinstance(tids,list) or not tids or len(tids)>100 or any(not isinstance(tid,str) or tid not in {t['id'] for t in self.tracks} for tid in tids):raise ValueError('Выберите треки из каталога')
                if not isinstance(names,list) or not 2<=len(names)<=10 or any(not isinstance(n,str) or not n.strip() or len(n)>200 for n in names):raise ValueError('Укажите 2–10 участников, по одному имени на строке')
                participants=list(dict.fromkeys(self.artist(n.strip()) for n in names))
                if len(participants)<2:raise ValueError('Нужны разные участники')
                self.record({'action':'credit','tracks':tids,'participants':participants},actor)
            elif op in ('folder-label','track-label'):
                from filemanager import ident as folder_id
                target=body.get('id');name=body.get('name')
                if op=='folder-label':
                    valid={folder_id('/'.join(p[:i])) for t in self.tracks for p in (t['folder'].split('/'),) for i in range(1,len(p)+1)}
                else:valid={t['id'] for t in self.tracks}
                if not isinstance(target,str) or target not in valid or not isinstance(name,str) or not name.strip() or len(name)>200:
                    raise ValueError('Нужна карточка и новое имя')
                self.record({'action':op,'target':target,'name':name.strip()},actor)
            elif op=='rename':
                kind=body.get('kind');target=body.get('id');name=body.get('name')
                if kind not in ('artists','releases') or not isinstance(target,str) or target not in self.data[kind] or not isinstance(name,str) or not name.strip() or len(name)>200:raise ValueError('Нужна карточка и новое имя')
                self.record({'action':'rename','kind':kind,'target':target,'name':name.strip()},actor)
            elif op=='confirm-release':
                target=body.get('id');mbid=body.get('mbid')
                if not isinstance(target,str) or target not in self.data['releases'] or not valid_mbid(mbid):raise ValueError('Нужен релиз и корректный MusicBrainz release ID')
                self.record({'action':'confirm_release','kind':'releases','target':target,'mbid':mbid.lower()},actor)
            else:raise ValueError('Неизвестная операция каталога')
            self.preview_cache=None
            self.lib.refresh_cards()
        return {'ok':True,'reindexing':False}
