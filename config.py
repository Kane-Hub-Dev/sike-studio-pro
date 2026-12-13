from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv
load_dotenv()
ROOT=Path(__file__).parent
@dataclass
class Config:
 data_dir:Path
 database_url:str
 production:bool=False
 cookie_secure:bool=False
 public_url:str='http://localhost:8010'
 mail_backend:str='file'
 smtp_host:str=''
 smtp_port:int=587
 smtp_user:str=''
 smtp_password:str=''
 smtp_from:str='Sike Studio <no-reply@sikestudio.me>'
 smtp_tls:bool=True
 setup_key:str=''
 @classmethod
 def env(cls):
  data=Path(os.getenv('SIKE_DATA_DIR',str(ROOT/'private'))).resolve();prod=os.getenv('SIKE_PRODUCTION','0')=='1'
  url=os.getenv('DATABASE_URL',f'sqlite:///{data}/platform.sqlite3')
  if url.startswith('postgres://'):url='postgresql+psycopg://'+url[len('postgres://'):]
  elif url.startswith('postgresql://'):url='postgresql+psycopg://'+url[len('postgresql://'):]
  return cls(data_dir=data,database_url=url,production=prod,cookie_secure=os.getenv('SIKE_COOKIE_SECURE','1' if prod else '0')=='1',public_url=os.getenv('PUBLIC_BASE_URL','http://localhost:8010').rstrip('/'),mail_backend=os.getenv('MAIL_BACKEND','file'),smtp_host=os.getenv('SMTP_HOST',''),smtp_port=int(os.getenv('SMTP_PORT','587')),smtp_user=os.getenv('SMTP_USERNAME',''),smtp_password=os.getenv('SMTP_PASSWORD',''),smtp_from=os.getenv('SMTP_FROM','Sike Studio <no-reply@sikestudio.me>'),smtp_tls=os.getenv('SMTP_STARTTLS','1')=='1',setup_key=os.getenv('SIKE_SETUP_KEY',''))
 def validate(self):
  self.data_dir.mkdir(parents=True,exist_ok=True)
  if self.production:
   if not self.cookie_secure or not self.public_url.startswith('https://'):raise RuntimeError('Production requires HTTPS PUBLIC_BASE_URL and secure cookies.')
   if self.mail_backend!='smtp' or not self.smtp_host:raise RuntimeError('Production requires configured SMTP. File mail is development only.')
  if self.mail_backend not in ['smtp','file']:raise RuntimeError('MAIL_BACKEND must be smtp or file')
