"""Locate place-specific terms and possible exclusions in a saved public page."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import unicodedata


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','svg','template'):
            self.skip += 1
        elif tag in ('br','p','li','tr','div','h2','h3','h4','hr'):
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in ('script','style','svg','template'):
            self.skip = max(0, self.skip - 1)
        elif tag in ('p','li','tr','div','h2','h3','h4'):
            self.parts.append('\n')

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


NEG = re.compile(r"\b(?:except\w*|exclu\w+|not|no|only|cannot|can't|must|restricted|unless|surcharge|extra|unavailable|ineligible|deplaning|local renters?|return flight|arriving passengers?|proof of travel|itinerary)\b|不可|除外|除く|のみ|できません|対象外|別途|限制|不支持|不适用|仅限|另收", re.I)


def locate(content, terms):
    parser = Text()
    parser.feed(content)
    parser.close()
    body = unicodedata.normalize('NFKC',''.join(parser.parts))
    lines = [' '.join(s.split()) for s in body.splitlines() if s.strip()]
    terms = [unicodedata.normalize('NFKC',t).casefold() for t in terms]
    for n, line in enumerate(lines):
        if any(t in line.casefold() for t in terms) or NEG.search(line):
            yield ' | '.join(lines[max(0,n-1):n+2])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('names',nargs='+')
    args = cli.parse_args()
    for line in dict.fromkeys(locate(args.source.read_text(encoding='utf-8'), args.names)):
        print(line)
    print('以上只是定位提示。没有匹配不表示适用，请查原文、折叠问答和生效日期。')
