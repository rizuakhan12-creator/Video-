from .media import *
from tempfile import TemporaryDirectory

LINES = """क्या बादल भी गाते हैं?
कल्पना कीजिए एक शांत झील की।
जहाँ शाम होते ही पहाड़ जागते हैं।
उनकी चोटियों से सुनहरी धूप उतरती है।
पानी पर छोटे सितारे तैरने लगते हैं।
एक बच्ची किनारे पर बैठी है।
उसके हाथ में एक पुरानी सीपी है।
वह सीपी को कान से लगाती है।
अचानक बादलों से एक धुन उतरती है।
ये तो उसकी माँ की लोरी है।
वह धीरे से धुन गुनगुनाती है।
झील में चाँद की परछाई खिल उठती है।
हर लहर उसके साथ गाने लगती है।
दूर तक पहाड़ भी झूम उठते हैं।
फिर सारी घाटी चुप हो जाती है।
लेकिन वो लोरी उसके दिल में
हमेशा के लिए बस जाती है।""".splitlines()


def demo(d):
    lines = (
        LINES
        if d == 60
        else (
            LINES[:6] + LINES[-2:]
            if d == 30
            else LINES[:4] + ["फिर झील भी गाने लगती है।"]
        )
    )
    scenes = [
        dict(prompt="Moonlit water " + str(i), motion=m)
        for i, m in enumerate(
            ["push", "up", "left", "pull", "down", "right", "push", "left"][
                : max(3, d // 7)
            ]
        )
    ]
    return dict(
        title="बादलों की लोरी",
        concept="झील की लोरी",
        narration=lines,
        scenes=scenes,
        caption="झील ने एक भूली हुई लोरी लौटाई।",
        hashtags=["#FantasyNature", "#कल्पना"],
    )
