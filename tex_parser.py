import argparse

from jsonc_parser.parser import JsoncParser
import time
from enum import Enum

from TexSoup import TexSoup
import os
from pathlib import Path
from deep_translator import GoogleTranslator
import translators as ts



def translate(to_lang: CVLanguage, text: str) -> str:
    time.sleep(0.5)
    # return GoogleTranslator(source="auto", target=to_lang).translate(text)
    return ts.translate_text(text, translator="bing", to_language=to_lang.value)

def translate_entry( entry: dict, to_lang: CVLanguage) -> str:
    try:
        return entry[to_lang.value]
    except KeyError:
        return f"No translation found for {to_lang.name}"

class CVLanguage(Enum):
    Polish = "pl"
    English = "en"

class CVContentParser:
    language:  CVLanguage

    def __init__(self, path: Path | str, language: CVLanguage):
        self.content = JsoncParser.parse_file(path)
        self.language = language

    def get_content(self, key) -> str:
        try:
            return self.content[key][self.language.value]
        except KeyError:
            if len(self.content[key].keys()) > 0:
                any_val = list(self.content[key].values())[0]
                # return translate(self.language, any_val)
                return "WIP TRANSLATION"

            return f"No translation to {self.language.name}"


    def about(self, type: str):
        return translate_entry(self.content['about'][type], self.language)

    @property
    def jobs(self):
        job_entry = lambda title, desc: (
            f"{title}\n"
            r"\begin{itemize}" "\n\t"
            r"\item" f" {desc}" "\n"
            r"\end{itemize}" "\n\n"
        )

        result = []
        for job in self.content['employment']:
            result.append( {
                'text': job_entry(
                translate_entry( job['title'], self.language),
                translate_entry( job['description'], self.language )
                ),
                'type': job['type'],
            } )

        return result


class CVTexParser:
    sections = {}

    def set_babel_lang(self, langs) -> None:
        is_babel = lambda cmd: any( arg.string == "babel" for arg in cmd.args )
        babel = next( filter(is_babel, self.soup.find_all("usepackage"))  )
        babel.args[0].string = langs

    def __init__(self, path: Path) -> None:
        with open(path, encoding="utf-8") as file:
            self.soup = TexSoup(file.read())

            self.sections = {}
            for section in self.soup.find_all("cvsection"):
                section_key = str(section.args)[2:-1]

                section_lists = section.find_all("itemize")
                section_texts = section.find_all("samepage")



                self.sections[section_key] = {
                    "lists": section_lists,
                    "texts": section_texts
                }
                print(f"{section_key}: {self.sections[section_key]}")
                # print("@", section.contents)

    def add_to_list(self, key, i, value) -> None:
        # print(self.sections[key]['lists'][i])
        self.sections[key]['lists'][i].append(r"\item " + value)

    def set_text(self, key, i, value) -> None:
        print(self.sections[key], key)
        self.sections[key]['texts'][i].string = f"\n\t\t{value}\n\t"

    def set_about(self, value) -> None:
        self.set_text("cvabouttitle", 0, value)

    def add_job(self, text) -> None:
        self.add_to_list( "cvemploymenttitle", 0, text)


    def set_rodo(self, text) -> None:

        is_rodo = lambda cmd: cmd.args[0].string == r"\cvclause"
        clause = next(filter( is_rodo, self.soup.find_all("newcommand") ))
        clause.args[-1].string = text.lstrip('\n')

    def show_github(self, remove: bool) -> None:
        if remove:
            self.soup.find('github').delete()
            print("Github removed")


    def save(self, path: Path) -> None:
        os.makedirs(path.parent, exist_ok=True)
        if path.exists(): os.remove(path)
        with open( path, "w",  encoding="utf-8" ) as file:
            file.write(repr(self.soup))


default_rodo = """
Wyrażam zgodę na przetwarzanie moich danych osobowych dla potrzeb niezbędnych do realizacji procesu rekrutacji zgodnie z Rozporządzeniem Parlamentu Europejskiego i Rady (UE) 2016/679 z dnia 27 kwietnia 2016 r. w sprawie ochrony osób fizycznych w związku z przetwarzaniem danych osobowych i w sprawie swobodnego przepływu takich danych oraz uchylenia dyrektywy 95/46/WE (RODO).
"""

parser = argparse.ArgumentParser()
parser.add_argument('--db', default=Path(__file__).parent / "content.jsonc", type=Path, help="Json database file")
parser.add_argument('-o', '--output', default=Path(__file__).parent / "out", type=Path, help="Path to output folder")
parser.add_argument("--rodo", default=default_rodo, type=str, help="Set a cutsom RODO clause")
parser.add_argument('-l', "--lang", type=CVLanguage, default=CVLanguage.Polish, help="Set the CV language")


args = parser.parse_args()
# ===== SETUP ======
cv = CVTexParser( Path(__file__).parent / "cv_src.tex" )

# set language
CV_LANG = args.lang
if CV_LANG == CVLanguage.Polish:
    cv.set_babel_lang("polish")
if CV_LANG == CVLanguage.English:
    cv.set_babel_lang("english")

# parse json database
content = CVContentParser( args.db, CV_LANG )



# ===== CV TYPE =====
cv_type = 'general' # it|general
cv.set_about( content.about(cv_type) )

if cv_type != 'it':
    cv.show_github(remove=True)



# ===== EMPLOYMENT ====
for job in content.jobs:
    cv.add_job( job['text'] )



# ===== RODO =====
cv.set_rodo( args.rodo )


# save tex file
cv.save( args.output / "cv.tex" )

# auto convert to pdf
# TODO


# TODO
# [] Skills
# [] Może edu
# [] Filtracja employment
# [] Spojniejszy system jezykowy
# [] Tłumaczenie na inne języki



