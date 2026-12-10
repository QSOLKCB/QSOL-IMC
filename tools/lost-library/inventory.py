# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Read-only lost-library inventory. All outputs are private, occurrence-scoped evidence."""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import os
from pathlib import Path
import re
import resource
import stat
import subprocess
import tempfile
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

REPO = Path(__file__).resolve().parents[2]
MAX_SOURCE = 128 * 1024**2
MAX_XML = 16 * 1024**2
MAX_TEXT = 32 * 1024**2
DOI = re.compile(r"(?i)(?<![\w.])10\.\d{4,9}/[-\w.;()/:%+]+", re.ASCII)
ORCID = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dXx]\b")
URL = re.compile(r"https?://[^\s<>\[\]{}\x00-\x1f]+",re.I)
CREDIT = re.compile(r"^(authors?|co[- ]?authors?|contributors?|reviewer|editors?|submitted by|prepared by|written by|by)\s*[:–—]\s*(.*)",re.I)
OTHER_FIELD = re.compile(r"^(?:abstract\b|summary\b|introduct\w*\b|references\b|keywords?\b|(?:\d+[.)]\s*)?(introduction|abstract)\b|(?:title|manuscript title|date|version|affiliations?|release year|submitted|resource type|licen[cs]e|institution|email|contact)\s*:|citation\s*:)",re.I)
VERSION = re.compile(r"\b(?:version\s*[:=]?\s*|v)(\d+(?:\.\d+){0,4}(?:[-.](?:alpha|beta|rc)\d*)?)(?![\w.])",re.I)
LICENCE = re.compile(r"\b(?:CC[ -]BY(?:[ -](?:NC|ND|SA)){0,2}(?:\s+\d\.\d)?|CC0(?:[- ]1\.0)?|(?:GNU |Mozilla )(?:Affero |General |Public |Lesser )+Licen[cs]e|(?:MPL|GPL|AGPL)[- ]\d(?:\.\d)?|MIT Licen[cs]e|Creative Commons Attribution(?:[- ](?:NonCommercial|ShareAlike|NoDerivatives))*(?:\s+\d\.\d)?)\b",re.I)
HOSTS = {'github.com','gitlab.com','zenodo.org','osf.io','figshare.com','authorea.com','academia.edu','codeberg.org','arxiv.org','archive.org','softwareheritage.org'}

def require(condition,message):
    if not condition: raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load_pinned(path,pin):
    data=path.read_bytes()
    require(sha(data)==pin,'unexpected reference digest for '+str(path))
    return json.loads(data)

def output(path, data, sources):
    p=path.resolve()
    require(not p.is_relative_to(REPO) and not any((parent/'.git/HEAD').is_file() or (parent/'.git').is_file() for parent in p.parents)
            and not any(p.is_relative_to(s.resolve()) for s in sources),
            'keep evidence outside source collections and repository')
    encoded=(json.dumps(data,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(encoded)
            f.flush()
            os.fsync(f.fileno())
            os.link(tmp,p)
        finally:
            tmp.unlink()
    print(p,sha(encoded))

def limits():
    resource.setrlimit(resource.RLIMIT_AS,(768*1024**2,768*1024**2))
    resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_TEXT,MAX_TEXT))
    resource.setrlimit(resource.RLIMIT_CPU,(35,35))

def native(args,raw):
    with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        p=subprocess.run(args,input=raw,stdout=out,stderr=err,timeout=45,
                         env={**os.environ,'LC_ALL':'C','TZ':'UTC'},preexec_fn=limits)
        err.seek(0); warnings=err.read()
        require(p.returncode==0,'native parser failed '+str(p.returncode))
        out.seek(0)
        return out.read().decode('utf-8',errors='replace'),sha(warnings) if warnings else None

def xml_part(z,name):
    info=z.getinfo(name)
    require(info.file_size<=MAX_XML and not info.flag_bits&1,'unsupported OOXML part')
    raw=z.read(info)
    require(b'<!DOCTYPE' not in raw.upper() and b'<!ENTITY' not in raw.upper() and b'\x00' not in raw,
            'unsupported XML declarations or encoding')
    return ET.fromstring(raw)

def source_text(suffix, raw):
    meta={}; link_rows=[]
    if suffix=='.pdf':
        require(raw.startswith(b'%PDF-'),'PDF magic mismatch')
        text,tw=native(['pdftotext','-enc','UTF-8','-','-'],raw)
        info,iw=native(['pdfinfo','-enc','UTF-8','-'],raw)
        fields=dict(re.findall(r'(?m)^([\w ]+?):[ \t]*(.*?)$',info))
        pages=text.split('\f')
        if pages and pages[-1]=='':pages.pop()
        require(int(fields['Pages'])==len(pages),'PDF page extraction coverage mismatch')
        meta={k:fields[k] for k in ('Title','Author','CreationDate','ModDate','Pages','JavaScript','Form','Encrypted') if k in fields}
        meta['parser_warning_hashes']=[h for h in (tw,iw) if h]
        meta['pages_without_searchable_words']=[i for i,s in enumerate(pages,1) if len(re.findall(r'\w',s))<12]
        blocks=[(f'page {i}, line {n}',line) for i,page in enumerate(pages,1) for n,line in enumerate(page.splitlines(),1)]
    elif suffix=='.docx':
        with ZipFile(io.BytesIO(raw)) as z:
            names=z.namelist()
            require(len(names)<=4096 and len(set(names))==len(names),'ambiguous OOXML member set')
            doc=xml_part(z,'word/document.xml')
            ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
            blocks=[(f'paragraph {n}', ''.join(t.text or '' for t in p.iter(ns+'t'))) for n,p in enumerate(doc.iter(ns+'p'),1)]
            if 'docProps/core.xml' in names:
                meta.update({t.tag.split('}')[-1]:t.text for t in xml_part(z,'docProps/core.xml') if t.tag.split('}')[-1] in ('title','creator','created','modified') and t.text})
            if 'word/_rels/document.xml.rels' in names:
                for rel in xml_part(z,'word/_rels/document.xml.rels'):
                    if rel.get('Type','').endswith('/hyperlink') and rel.get('TargetMode')=='External':
                        link_rows.append(('hyperlink '+str(rel.get('Id')), rel.get('Target','')))
            meta['embedded_media_parts']=sum(n.startswith('word/media/') for n in names)
            meta['macro_or_embedding_parts']=sum('vbaproject' in n.casefold() or n.startswith('word/embeddings/') for n in names)
    elif suffix=='.txt':
        blocks=[(f'line {n}',line) for n,line in enumerate(raw.decode('utf-8-sig').splitlines(),1)]
    else:
        raise ValueError('unsupported file format')
    return [(loc,' '.join(s.split())) for loc,s in blocks if s.strip()],link_rows,meta

def valid_orcid(value):
    digits=value.replace('-','').upper()
    total=0
    for c in digits[:-1]:total=(total+int(c))*2
    return '0123456789X'[(12-total%11)%11]==digits[-1]

def clean(line):
    return line.strip(' #*•\t').replace('**','')

def frontmatter(lines,principal):
    """Retain opening observations; assign roles only when the document supplies a label."""
    front=[(loc,clean(line)) for loc,line in lines[:30]
           if not re.match(r'^Posted on .*?doi\.org/',line,re.I)]
    credits=[]; before=None
    review=any(re.match(r'^(?:formal\s+)?(?:peer\s+)?review\b|^reviewer\s*:',v,re.I) for _,v in front[:12])
    for i,(loc,line) in enumerate(front):
        if OTHER_FIELD.match(line) and re.match(r'^(abstract|introduction|references|\d+[.)] )',line,re.I) and i>1:break
        m=CREDIT.match(line)
        if m:
            role=m.group(1)
            block=[(loc,m.group(2))] if m.group(2) else []
            for loc2,next_line in front[i+1:i+7]:
                if CREDIT.match(next_line) or OTHER_FIELD.match(next_line) or next_line.startswith('Posted on '):break
                if m.group(2):break
                if len(next_line)>180:break
                block.append((loc2,next_line))
            credits.append({'role_label':role,'scope':'review-context: distinguish reviewed work from reviewer' if review else 'opening labelled credit',
                            'locator':loc,'lines':[{'at':n,'text':v[:320]} for n,v in block]})
            if before is None:before=i
        elif principal and re.match(re.escape(principal)+r'(?:\b|\d|QSOL)',line,re.I) and len(line)<=190 and i<12 and not credits:
            credits.append({'role_label':None,'scope':'unlabelled opening name candidate','locator':loc,
                            'lines':[{'at':loc,'text':line}]})
            if before is None:before=i
    fields=[]
    for loc,line in front[:before if before is not None else 6]:
        if not line:continue
        if re.match(r'^\d+[.)]\s*cover page|^cover page$|^page \d+',line,re.I):continue
        if re.match(r'^(?:title|manuscript title)\s*:',line,re.I):
            if fields:break
            line=line.split(':',1)[1].strip()
        elif OTHER_FIELD.match(line) or re.match(r'^(?:orcid|https?://|keywords|posted on|affiliation|\d+[.)] )',line,re.I):break
        if len(line)>260:break
        fields.append({'at':loc,'text':line})
    return {'opening_title_candidate':fields,'title_basis':'bounded printed opening lines; manual review required',
            'credit_observations':credits,'review_context':review}

def trim_doi(value):
    value=value.rstrip('.,;:')
    while value.endswith(')') and value.count(')')>value.count('('):
        value=value[:-1]
    return value

def observations(lines,links,principal):
    result=frontmatter(lines,principal)
    # Some preprints have a sparse wrapper. Keep the cover credit separate from
    # the printed manuscript opening so a platform byline never replaces collaborators.
    if any('Posted on ' in line and 'doi.org/' in line for _,line in lines[:25]):
        manuscript=frontmatter([(loc,line) for loc,line in lines if loc.startswith('page 2,')],principal)
        result['second_page_opening']=manuscript
        if not result['opening_title_candidate'] and manuscript['opening_title_candidate']:
            result['opening_title_candidate']=manuscript['opening_title_candidate']
            result['title_basis']='second-page printed opening candidate after preprint cover'
    mentions=defaultdict(list)
    reference_section=False
    for loc,line in [*lines,*links]:
        if re.fullmatch(r'(?:\d+[.)]?\s*)?(?:references|bibliography|works cited)[:.]?',clean(line),re.I):
            reference_section=True
        for regex,label in [(DOI,'doi'),(ORCID,'orcid'),(LICENCE,'licence'),(URL,'url')]:
            for m in regex.finditer(line):
                val=m.group().rstrip('.,;)')
                scope='reference-section' if reference_section else 'textual mention'
                if label=='doi':
                    val=trim_doi(m.group())
                    if re.match(r'Posted on .+? [—|] .+? [—|] https?://doi\.org/',line,re.I):
                        scope='platform preprint banner'
                    elif re.match(r'^\W*(?:document|article|publication|preprint|version)?\s*DOI\s*:',clean(line),re.I) and not reference_section:
                        scope='labelled DOI; subject requires review'
                    elif re.search(r'\bdoi\b.{0,24}\b(?:all|series|collection)\b',line,re.I):
                        scope='collection DOI statement'
                elif label=='url':
                    try: host=(urlsplit(val).hostname or '').lower()
                    except ValueError: continue
                    if host in ('creativecommons.org','www.creativecommons.org') and '/licenses/' in val:
                        mentions[('licence_url',val,'linked terms; scope requires review')].append(loc)
                    if not any(host==h or host.endswith('.'+h) for h in HOSTS):continue
                if label=='licence':
                    scope='platform preprint banner' if line.startswith('Posted on ') else 'licence mention; scope requires review'
                label_key='repository_url' if label=='url' else label
                mentions[(label_key,val,scope)].append(loc)
    result['mentions']=[{'kind':kind,'value':val,'scope':scope,'locators':list(dict.fromkeys(locs)),
                         **({'checksum_valid':valid_orcid(val)} if kind=='orcid' else {})}
                        for (kind,val,scope),locs in sorted(mentions.items())]
    relation=re.compile(r'\b(?:is (?:a |an )?(?:version|revision|preprint|supplement) of|revised version of|supersedes|superseded by|extends (?:the |our )?(?:preprint|paper|work)|companion (?:paper|dataset)|published as)\b',re.I)
    result['explicit_relationship_mentions']=[{'at':loc,'phrase':line[max(0,m.start()-45):m.end()+160],
                                              'same_line_dois':[trim_doi(v.group()) for v in DOI.finditer(line)]}
                                             for loc,line in lines for m in relation.finditer(line)]
    result['opening_versions']=[{'at':loc,'value':m.group()} for loc,line in lines[:16] for m in VERSION.finditer(line)]
    return result

def extract(args):
    roots=[Path(path).absolute() for _,path in args.collection]
    require(len(set(n for n,_ in args.collection))==len(roots),'duplicate collection label')
    require(len({r.resolve() for r in roots})==len(roots),'duplicate source directory')
    records=[]
    for (label,_),root in sorted(zip(args.collection,roots)):
        require(root.is_dir() and not root.is_symlink(),'invalid collection directory')
        for p in sorted(root.rglob('*')):
            mode=p.lstat().st_mode
            if stat.S_ISDIR(mode):continue
            name=p.relative_to(root).as_posix()
            require(stat.S_ISREG(mode) and p.resolve()==root.resolve()/name,'linked or special source '+name)
            require(p.stat().st_size<=MAX_SOURCE,'source over inspection bound')
            raw=p.read_bytes()
            row=dict(collection=label,path=name,sha256=sha(raw),bytes=len(raw),format=p.suffix.lower().lstrip('.'),
                     public_admission=False,redistribution='held for file-specific rights, privacy and owner review')
            try:
                lines,links,meta=source_text(p.suffix.lower(),raw)
                row.update(parser='PASS',embedded_metadata=meta,
                           readable_nonempty_blocks=len(lines),**observations(lines,links,args.principal))
            except (ValueError,OSError,KeyError,ET.ParseError,BadZipFile,subprocess.SubprocessError) as err:
                row.update(parser='HELD',reason=str(err))
            records.append(row)
    output(args.out,{'schema':'qsol.private.lost-library.extraction.v1','principal_name_locator':args.principal,'occurrences':records},roots)

def compare(args):
    ext,master,vault,audit=[load_pinned(Path(p),pin) for p,pin in (args.extract,args.master,args.vault,args.audit)]
    require(ext['schema']=='qsol.private.lost-library.extraction.v1','unexpected extraction schema')
    indexes=[]
    for rows in (master['members'],vault['occurrences']):
        index=defaultdict(list)
        for row in rows:index[row['sha256']].append(row)
        indexes.append(index)
    audited=defaultdict(list)
    for r in audit['records']:
        if r.get('doi'):audited[r['doi'].casefold()].append({'status':r['status'],'held_review':r.get('held_review'),'source_record_id':r['source_record_id']})
    held_count=0
    grouped=defaultdict(list); bydoi=defaultdict(list); titles=defaultdict(list)
    for doc in ext['occurrences']:
        ref={'collection':doc['collection'],'path':doc['path'],'sha256':doc['sha256']}
        grouped[doc['sha256']].append(ref)
        matched_master,matched_vault=[idx.get(doc['sha256'],[]) for idx in indexes]
        require(all(i['bytes']==doc['bytes'] for i in matched_master+matched_vault),'content size disagrees with reference')
        doc['master_matches']=[{'path':r['path'],'basis':r.get('basis')} for r in matched_master]
        doc['vault_matches']=[{'occurrence_id':r['occurrence_id'],'source_path':r['source_path'],'prior_disposition':r['disposition']} for r in matched_vault]
        doc['fixity_status']='exact bytes in earlier inventory' if matched_master or matched_vault else 'previously unseen in compared byte inventories'
        doi_refs=defaultdict(set)
        for m in doc.get('mentions',[]):
            if m['kind']=='doi':doi_refs[m['value'].casefold()].add(m['scope'])
        doc['audit_doi_crosswalk']=[{'doi':d,'roles':sorted(scopes),'registry_audit_records':audited.get(d,[])} for d,scopes in sorted(doi_refs.items())]
        for d,scopes in doi_refs.items():
            if 'platform preprint banner' in scopes or 'labelled DOI; subject requires review' in scopes:
                bydoi[d].append(ref)
        credit=doc.get('credit_observations',[])
        if doc.get('review_context'): state='review context; distinct roles require inspection'
        elif any(re.search(r"\s(?:&|and)\s", text['text'], re.I) for c in credit
                 if (c['role_label'] or '').lower() in ('author','authors','co-authors','coauthors','co authors')
                 for text in c['lines']):
            state='multiple names suggested by joined opening author line; inspect exact credits'
        elif any(c['role_label'] and c['role_label'].lower() in ('authors','co-authors','coauthors','co authors') and c['lines'] for c in credit):
            state='plural author label; inspect byline and attribution scope'
        elif credit:state='opening credit observed; identity requires review'
        else:state='unresolved printed creator'
        doc['credit_disposition']=state
        if doc['parser']=='HELD':held_count+=1
        title=' '.join(r['text'] for r in doc.get('opening_title_candidate',[]))
        if title and len(title)>=12:titles[' '.join(title.casefold().split())].append(ref)
    cross=lambda idx,field:[{field:v,'occurrences':group} for v,group in sorted(idx.items()) if len(group)>1]
    result={'schema':'qsol.private.lost-library.inventory.v1','pins':{n:getattr(args,n)[1] for n in ('extract','master','vault','audit')},
            'master_comparison_scope':master['scope'],'master_comparison_limits':master['limits'],
            'new_master_or_vault_admissions':0,'public_approvals':0,
            'occurrences':ext['occurrences'],'exact_duplicate_groups':cross(grouped,'sha256'),
            'shared_labelled_doi_review_candidates':cross(bydoi,'doi'),
            'same_opening_title_review_candidates':cross(titles,'normalized_opening'),
            'counts':{'collections':dict(Counter(r['collection'] for r in ext['occurrences'])),'occurrences':len(ext['occurrences']),
                      'distinct_content_hashes':len(grouped),'parser_holds':held_count,
                      'master_comparison_hashes':len(indexes[0]),'vault_comparison_hashes':len(indexes[1])}}
    output(args.out,result,[])

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='operation',required=True)
    a=sub.add_parser('extract')
    a.add_argument('--collection',nargs=2,action='append',required=True,metavar=('LABEL','DIRECTORY'))
    a.add_argument('--principal',help='Look for this exact printed name as a review lead')
    a.add_argument('--out',required=True,type=Path)
    b=sub.add_parser('compare')
    for label in ('extract','master','vault','audit'):
        b.add_argument('--'+label,required=True,nargs=2,metavar=('FILE','SHA256'))
    b.add_argument('--out',required=True,type=Path)
    args=p.parse_args()
    (extract if args.operation=='extract' else compare)(args)

if __name__=='__main__':
    main()
