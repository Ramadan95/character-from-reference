# OPTIONAL step: an independent look at the review pictures by ANOTHER model ("a second pair of eyes").
#   py ask_reviewer.py <review dir made by review.py> [cmd="<reviewer command>"] [note="what this character is"] [timeout=1500]
# Builds five sheets from the lit_* and clay_* pictures and a prompt with the defect checklist (reviewer_prompt.txt).
# The reviewer gets ONLY the pictures and the checklist - never your own opinion of the model (it would just agree with it).
# Its answer is a list of suspects, not a verdict: every item is then checked by eye on the full-size picture.
#
# Reviewer command: the `cmd=` argument or the REVIEWER_CMD environment variable. The prompt goes to the command on stdin.
# Placeholders in the command:
#   {dir}          the review folder
#   {out}          where the answer should go (<dir>/reviewer.md); if the command does not write it, its stdout is saved there
#   {prompt_file}  the prompt as a file (for tools that do not read stdin)
#   {images}       every sheet as a separate argument
#   {images:-i}    every sheet with a flag before it: -i a.jpg -i b.jpg ...
# Example for a CLI agent of another vendor that takes images with -i and reads the prompt from stdin:
#   cmd="<agent-cli> exec --read-only -o {out} {images:-i} -"
# Without a command the script only prepares the sheets and the prompt: attach them by hand to a chat with another model
# and save its answer as reviewer.md.
import sys, os, json, shlex, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2: sys.exit('usage: py ask_reviewer.py <review dir> [cmd="..."] [note="..."] [timeout=1500]')
D = sys.argv[1].replace('\\', '/').rstrip('/') + '/'
opts = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a)
CMD = opts.get('cmd') or os.environ.get('REVIEWER_CMD', '')

SHEETS = [('lit_full', 500, 'sheet_lit_full.jpg'), ('lit_up', 600, 'sheet_lit_up.jpg'), ('lit_head', 600, 'sheet_lit_head.jpg'),
          ('clay_full', 500, 'sheet_clay_full.jpg'), ('clay_up', 600, 'sheet_clay_up.jpg')]
imgs = []
for pre, cell, name in SHEETS:
    if not os.path.exists(D + pre + '_000.png'): continue
    subprocess.run([sys.executable, os.path.join(HERE, 'contact_sheet.py'), D, pre, D + name, str(cell), '4'], check=True, stdout=subprocess.DEVNULL)
    imgs.append(D + name)

rep = json.load(open(D + 'review.json', encoding='utf8')) if os.path.exists(D + 'review.json') else {}
cross = '\n'.join(f'  {k}: {v[0]} + {v[1]} граней' for k, v in list(rep.get('crossing_faces', {}).items())[:20]) or '  нет данных'
PROMPT = f"""Ты - строгий приёмщик 3D-модели игрового персонажа. Тебе приложены листы картинок одной модели с 8 сторон
(подписи над каждой картинкой: спереди, спереди-слева, слева, сзади-слева, сзади, сзади-справа, справа, спереди-справа).
Листы lit - модель со светом и текстурами (так она выглядит в игре): целиком, верх, голова.
Листы clay - та же модель без текстур, серая; КРАСНЫМ закрашены места, где грани одной детали проходят сквозь грани другой.
{('Что это за персонаж: ' + opts['note']) if 'note' in opts else ''}

Персонаж собран из отдельных деталей (тело, голова, волосы, одежда, броня, оружие). Задача сборки - чтобы он выглядел ЦЕЛЬНЫМ,
а не собранным из кусков. Найди всё, что этому мешает. Ничего не запускай и не правь, только смотри на картинки.

Проверь по списку и по каждому пункту напиши, что нашёл:
1. Пробивания: деталь проходит сквозь другую деталь или сквозь тело (на clay это красное; отличай нормальное прилегание
   одежды к телу от того, что видно снаружи как торчащий сквозь ткань кусок).
2. Висящие детали и зазоры: деталь не касается того, на чём должна лежать, парит, видна щель.
3. Голая кожа или пустота там, где её быть не должно (между деталями одежды, под бронёй).
4. Рваные края, дыры, обрывки, зубцы, колючая или мятая поверхность.
5. Посадка и размер: головной убор сидит как шапочка или как мешок, броня велика или мала, пояс не на талии, парные детали
   на разной высоте или разного размера.
6. Цельность вида: детали будто из разных наборов - разный оттенок одного цвета, разная детализация, разный стиль, разный блеск.
7. Волосы: ком, плоские, проходят через одежду или плечи, обрываются.
8. Кисти: по 5 пальцев, пальцы не слиплись.
9. Силуэт: что читается плохо или странно издалека.

Числа пересечений граней по парам деталей (сколько граней каждой из двух деталей пересекаются):
{cross}

Формат ответа, по-русски, без похвалы и без общих слов:
- Таблица брака: номер | где (сторона и место на теле) | что не так | тяжесть (критично / заметно / мелочь) | насколько уверен (точно / вероятно / не уверен).
- Три самых заметных изъяна, которые зритель увидит первыми.
- Оценка цельности от 1 до 10 и одной строкой - принимать или нет.
Пиши только то, что видно на картинках. Если чего-то не разглядеть - так и напиши, не додумывай."""

PROMPT_FILE = D + 'reviewer_prompt.txt'; OUT = D + 'reviewer.md'
open(PROMPT_FILE, 'w', encoding='utf8').write(PROMPT)

if not CMD:
    print('REVIEWER no command given (cmd=... or REVIEWER_CMD): prepared for a manual review')
    print('  prompt :', PROMPT_FILE)
    for im in imgs: print('  sheet  :', im)
    print('  attach the sheets and the prompt to another model, save its answer as', OUT)
    sys.exit(0)

cmd = []
for tok in shlex.split(CMD, posix=(os.name != 'nt')):
    tok = tok.strip('"')
    if tok == '{images}': cmd += imgs; continue
    if tok.startswith('{images:') and tok.endswith('}'):
        flag = tok[len('{images:'):-1]
        for im in imgs: cmd += [flag, im]
        continue
    cmd.append(tok.replace('{dir}', D).replace('{out}', OUT).replace('{prompt_file}', PROMPT_FILE))
if os.path.exists(OUT): os.remove(OUT)
r = subprocess.run(cmd, input=PROMPT.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=int(opts.get('timeout', 1500)))
open(D + 'reviewer_log.txt', 'wb').write(r.stdout)
if not os.path.exists(OUT) and r.returncode == 0 and r.stdout.strip():
    open(OUT, 'wb').write(r.stdout)      # the command printed its answer instead of writing {out}
print('REVIEWER exit', r.returncode, '->', OUT if os.path.exists(OUT) else 'no answer, see reviewer_log.txt')
