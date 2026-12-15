"""Conservative validation for private workspace uploads, not the source vault."""
import io,re,unicodedata,warnings
from pathlib import PurePath
from PIL import Image,UnidentifiedImageError

MAX_FILE = 5 * 1024 * 1024
MAX_USER = 25 * 1024 * 1024
MAX_PIXELS = 16_000_000
TYPES = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.txt':'text/plain'}
DANGEROUS = {'exe','com','bat','cmd','sh','js','mjs','cjs','html','htm','svg','php','py','ps1','jar','msi','dll','scr','asp','aspx','jsp'}


def validate_upload(filename, media_type, content):
 name=unicodedata.normalize('NFC',filename or '')
 if (not name or len(name)>180 or name in ('.','..') or '/' in name or '\\' in name
     or any(unicodedata.category(c).startswith('C') for c in name) or name.strip()!=name):
  raise ValueError('Invalid filename')
 suffix=PurePath(name).suffix.lower()
 if suffix not in TYPES or media_type!=TYPES[suffix] or any(part.lower() in DANGEROUS for part in name.split('.')[1:]):
  raise ValueError('Unsupported file type')
 if not content or len(content)>MAX_FILE:raise ValueError('File size must be between 1 byte and 5 MiB')
 if suffix=='.txt':
  try: data=content.decode('utf-8')
  except UnicodeDecodeError:raise ValueError('Text files must be UTF-8')
  if any(ord(c)<32 and c not in '\n\r\t' for c in data):raise ValueError('Invalid text content')
 else:
  try:
   with warnings.catch_warnings():
    warnings.simplefilter('error',Image.DecompressionBombWarning)
    with Image.open(io.BytesIO(content)) as image:
     if image.format != ('PNG' if suffix=='.png' else 'JPEG') or image.width*image.height>MAX_PIXELS:
      raise ValueError('Image format or dimensions are not allowed')
     image.verify()
  except (UnidentifiedImageError,OSError,Image.DecompressionBombError,Image.DecompressionBombWarning,SyntaxError):raise ValueError('Invalid image')
 return name,TYPES[suffix]


def safe_preview(content):
 with Image.open(io.BytesIO(content)) as image:
  image.thumbnail((1600,1600))
  if image.mode not in ('RGB','RGBA'):image=image.convert('RGBA')
  output=io.BytesIO();image.save(output,format='PNG');return output.getvalue()
