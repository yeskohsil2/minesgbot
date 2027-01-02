import ast
import os
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

keys=dict(WEBHOOK_URL='WURL',WEBHOOK_SECRET='WSEC',BOT_TOKEN='BTOK',BOT_USERNAME='BNAME',
 DEFAULT_ADMIN_IDS='DAIDS',admins_raw='adm_raw',_configured_admin_ids='_con_ai',
 UNRESTRICTED_OWNER_ID='OID',ADMIN_LOG_CHAT_ID='ALID',ADMIN_LOG_INTERVAL='ALINT',
 owners_raw='own_raw',OWNER_IDS='OWID',BASE_DIR='BADI',SQLITE_DB_PATH='DBP',ALLOWED_API_IPS='API_IPS')
cfg=set(keys.values())|{'HOST','PORT','ADMINS'}
files=['2minesg.html','public/m.css','public/games.js','public/pick.js','public/upgrade','localization.py','public/shaft.js','public/mine/falling.js','public/mine/shared.js',
 'public/mine/index.html','public/mine/falling.css']

def settings(code):
 for n in ast.parse(code).body:
  if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
   k=n.targets[0].id
   k=keys.get(k,k)
   if k in cfg:yield k,n

def update():
 os.chdir(Path(__file__).resolve().parent)
 rev=subprocess.check_output(['git','rev-parse','--verify','origin/main'],text=True).strip()
 src=subprocess.check_output(['git','show',rev+':main.py']).decode()
 path=Path('main.py')
 old=dict(settings(path.read_text(encoding='utf-8')))
 new=dict(settings(src))
 if cfg-new.keys() or {'WURL','WSEC','BTOK','DBP'}-old.keys():
  raise SystemExit('Не удалось сопоставить настройки. Файлы не изменены.')
 lines=src.splitlines(True)
 for k,n in old.items():
  for x in ast.walk(n.value):
   if isinstance(x,ast.Name):x.id=keys.get(x.id,x.id)
  t=new[k]
  if ast.dump(t.value)!=ast.dump(n.value):
   lines[t.lineno-1]=k+'='+ast.unparse(n.value)+'\n'
   lines[t.lineno:t.end_lineno]=['']*(t.end_lineno-t.lineno)
 code=''.join(lines)
 compile(code,'main.py','exec')
 with NamedTemporaryFile(dir='.',delete=False) as tmp:
  tmp.write(code.encode())
 try:
  subprocess.run(['git','restore','--worktree','--overlay','--source='+rev,'--',*files],check=True)
  os.replace(tmp.name,path)
 finally:
  Path(tmp.name).unlink(missing_ok=True)
 print('Обновлено до',rev[:7])

if __name__=='__main__':
 try:update()
 except SyntaxError as e:raise SystemExit(f'Ошибка Python в строке {e.lineno}. Файлы не изменены.') from None
