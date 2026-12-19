"""The cast picture to attach when asking Gemini for a new character: Ludmilla: Winter Owner front/back and Snow White
front/back, 4x nearest on white. The user (2026-12-19) found Ludmilla's sheet the best one so far and will attach her
instead of Scarlet (“그래서 앞으로 홍련이 아닌 루드밀라를 올려서 뽑을려고 해”). Both are the finished 96px idles, at the
same scale, so run this again when one of them changes. Writes cast-reference-ludmilla-snow.png."""
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
ART = HERE.parent
SCALE, GAP = 4, 10
CAST = ['ludmilla-winter-owner-idle-96-v1/idle-se.png', 'ludmilla-winter-owner-idle-96-v1/idle-ne.png',
        'snow-white-eyelight-96-v1/idle-se.png', 'snow-white-idle-96-v2/idle-ne.png']

if __name__ == '__main__':
    sheet = Image.new('RGBA', (128 * 4 + GAP * 3, 128), 'white')
    for i, p in enumerate(CAST): sheet.alpha_composite(Image.open(ART / p).convert('RGBA'), (i * (128 + GAP), 0))
    im = sheet.convert('RGB').resize((sheet.width * SCALE, sheet.height * SCALE), Image.NEAREST)
    im.save(HERE / 'cast-reference-ludmilla-snow.png'); print(im.size)
