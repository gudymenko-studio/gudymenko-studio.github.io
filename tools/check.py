"""Перевірка перед публікацією: python3 tools/check.py"""
import pathlib,re,subprocess,sys
from PIL import Image
root=pathlib.Path(__file__).resolve().parent.parent;t=(root/'index.html').read_text();bad=[]
W=re.findall(r"^\{v:'([\w-]+)'",t,re.M)+re.findall(r"more:\['([\w-]+)'",t)+['reel']
need={f'{w}.{e}' for w in W for e in('jpg','mp4')}|set(re.findall(r'(?:src|href)="([\w-]+\.\w+)"',t))|{'og.jpg','404.html','.nojekyll'}
bad+=[f'немає файлу {n}' for n in sorted(need) if not(root/n).exists()]
keep=need|{'index.html','README.md','robots.txt'}
files=subprocess.check_output(['git','ls-files','-co','--exclude-standard'],cwd=root,text=True).split('\n')[:-1]
bad+=[f'зайвий файл {f}' for f in files if f not in keep and not f.startswith('tools/')]
for f in files:
    p=root/f;s=p.stat().st_size
    if s>50e6:bad.append(f'{f}: більше 50 МБ')
    if f.endswith('.jpg') and len(Image.open(p).getexif()):bad.append(f'{f}: є метадані')
    if p.suffix in('.html','.md','.py','.txt','.cjs') and re.search(r'(sk_[0-9a-f]{20}|gh[pousr]_\w{20}|github_pat_\w{10}|Bearer \w{10}|\+?380\d{9}|[\w.]+@(icloud|gmail)\.com)',p.read_text()):bad.append(f'{f}: схоже на секрет або особисті дані')
if t.count('href="https://t.me/gudymenko_studio"')!=2:bad.append('кнопка Telegram')
mb=sum((root/f).stat().st_size for f in files)/1e6
if mb>900:bad.append('сайт майже 1 ГБ: межа GitHub Pages')
print('\n'.join(bad) or f'Усе гаразд: {len(files)} файлів, {mb:.0f} МБ');sys.exit(bool(bad))
