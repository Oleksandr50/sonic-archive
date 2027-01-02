def choose(ar,body,admin):
    if not getattr(ar,'docker',False):return body
    target=body.get('target','music');selected=body.get('location')
    if target not in ('music','books'):raise ValueError('destination')
    candidates=[x for x in ar.secondary() if x.get('media')==target and x.get('writable') and (admin or 'drop' in x)]
    if selected:
        if not any(x['id']==selected for x in candidates):raise ValueError('destination')
    elif len(candidates)==1:selected=candidates[0]['id']
    elif candidates or getattr(ar,'planned',[]) or str(ar.root)=='/media/library':raise ValueError('Choose a writable library')
    if selected:ar.output(selected,target)
    return dict(body,location=selected or '')
