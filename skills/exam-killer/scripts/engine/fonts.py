
"""Use Windows' full faces when present, and OFL subsets on other systems."""
import os
from pathlib import Path
from reportlab import __file__ as reportlab_location

HERE=Path(__file__).resolve().parent/'design'
FONTS=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
SYSTEM=('cambria.ttc','cambriab.ttf','cambriai.ttf','msyh.ttc','msyhbd.ttc',
        'simsun.ttc','seguisym.ttf','segoeui.ttf','seguisb.ttf','consola.ttf','arialbd.ttf')


def exact():
    return (os.name=='nt' and not os.environ.get("BANK_PORTABLE") and
            all((FONTS/f).is_file() for f in SYSTEM))


def face(name):
    native=FONTS/name
    if exact():
        return str(native)
    base={'cambriab.ttf':'serif705','cambriai.ttf':'serif705','cambria.ttc':'serif435',
          'arialbd.ttf':'sans620','segoeui.ttf':'sans375','seguisb.ttf':'sans620',
          'seguisym.ttf':'chinese','msyh.ttc':'chinese','msyhbd.ttc':'chinese',
          'simsun.ttc':'chinese','consola.ttf':'sans375'}
    if name=='consola.ttf':
        mono=Path(reportlab_location).parent/'fonts/Vera.ttf'
        if mono.exists():return str(mono)
    return str(HERE/(base[name]+'.ttf'))
