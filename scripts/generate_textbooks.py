#!/usr/bin/env python3
"""Build 12 plain-language LASU course textbooks from the study hub lesson library."""
from __future__ import annotations
import os, re, json, html, subprocess, zipfile
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, KeepTogether, HRFlowable
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"textbooks-pdf"
OUT.mkdir(exist_ok=True)
BRAND="BY JAGX & JRILICENSE"
TARGET_PAGES=100
LESSON_PAGES=70
QUESTION_PAGES=20
FRONT_PAGES=5
END_PAGES=5

def load_data():
    js = r"""
const fs=require('fs');
global.window=global;
eval(fs.readFileSync('deep-lessons.js','utf8'));
const source=fs.readFileSync('index.html','utf8');
const start=source.indexOf('const raw=[');
const end=source.indexOf('\n];',start);
if(start<0||end<0) throw new Error('Could not locate course catalogue');
const rows=[...source.slice(start,end).matchAll(/\["([^"]+)","([^"]+)","([^"]+)","([^"]+)"\]/g)];
const courses=rows.map(m=>({code:m[1],name:m[2],priority:m[3],topics:m[4].split('|')}));
for(const c of courses) for(const topic of c.topics) {
 let parts=window.DEEP_LESSONS?.[c.code]?.[topic];
 if(!parts) parts=window.makeDeepLesson(c.code,c.name,topic);
 if(!Array.isArray(parts)||parts.length!==4) throw new Error('Missing four-part lesson: '+c.code+' / '+topic);
 c.lessons ||= {};
 c.lessons[topic]=parts;
}
process.stdout.write(JSON.stringify(courses));
"""
    result=subprocess.run(["node","-e",js],cwd=ROOT,text=True,capture_output=True,check=True)
    return json.loads(result.stdout)

def setup_fonts():
    candidates=[
      ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf","BookSans"),
      ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","BookSans-Bold")
    ]
    for path,name in candidates:
        if Path(path).exists():
            try: pdfmetrics.registerFont(TTFont(name,path))
            except Exception: pass
    if "BookSans" in pdfmetrics.getRegisteredFontNames():
        return "BookSans","BookSans-Bold" if "BookSans-Bold" in pdfmetrics.getRegisteredFontNames() else "BookSans"
    return "Helvetica","Helvetica-Bold"

FONT,FONT_BOLD=setup_fonts()
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitleX",fontName=FONT_BOLD,fontSize=25,leading=31,alignment=TA_CENTER,textColor=colors.HexColor("#152642"),spaceAfter=12))
styles.add(ParagraphStyle(name="CoverSubX",fontName=FONT,fontSize=13,leading=20,alignment=TA_CENTER,textColor=colors.HexColor("#53627a")))
styles.add(ParagraphStyle(name="H1X",fontName=FONT_BOLD,fontSize=18,leading=23,textColor=colors.HexColor("#14243c"),spaceAfter=9))
styles.add(ParagraphStyle(name="H2X",fontName=FONT_BOLD,fontSize=12,leading=16,textColor=colors.HexColor("#315c8a"),spaceBefore=6,spaceAfter=4))
styles.add(ParagraphStyle(name="BodyX",fontName=FONT,fontSize=9.4,leading=14.2,textColor=colors.HexColor("#202b3a"),spaceAfter=7))
styles.add(ParagraphStyle(name="SmallX",fontName=FONT,fontSize=8.2,leading=11.5,textColor=colors.HexColor("#536174"),spaceAfter=4))
styles.add(ParagraphStyle(name="CalloutX",fontName=FONT,fontSize=9,leading=13.5,leftIndent=8,rightIndent=7,borderColor=colors.HexColor("#b8c8da"),borderWidth=.6,borderPadding=7,backColor=colors.HexColor("#f3f7fb"),spaceBefore=4,spaceAfter=7))
styles.add(ParagraphStyle(name="QuestionX",fontName=FONT_BOLD,fontSize=9.1,leading=13,textColor=colors.HexColor("#172f4c"),spaceBefore=4,spaceAfter=2))
styles.add(ParagraphStyle(name="AnswerX",fontName=FONT,fontSize=8.4,leading=12.2,textColor=colors.HexColor("#27364a"),leftIndent=9,spaceAfter=5))
styles.add(ParagraphStyle(name="ListX",fontName=FONT,fontSize=9.2,leading=13.8,leftIndent=14,firstLineIndent=-8,spaceAfter=4))
styles.add(ParagraphStyle(name="TinyX",fontName=FONT,fontSize=7.4,leading=10,textColor=colors.HexColor("#536174")))

def clean(s):
    s=str(s or "")
    s=re.sub(r"\s+"," ",s).strip()
    return s

def para(s,style="BodyX"):
    return Paragraph(escape(clean(s)),styles[style])

def split_sentences(text):
    return re.split(r"(?<=[.!?])\s+",clean(text))

def clip_words(text,limit=170):
    words=clean(text).split()
    if len(words)<=limit:return " ".join(words)
    return " ".join(words[:limit]).rstrip(" ,;:")+"."

def words_for_page(parts,limit=310):
    text=" ".join(parts)
    return clip_words(text,limit)

def page_header(canvas,doc):
    canvas.saveState()
    w,h=A4
    if doc.page>1:
        canvas.setStrokeColor(colors.HexColor("#d7e0eb"))
        canvas.line(18*mm,h-15*mm,w-18*mm,h-15*mm)
        canvas.setFont(FONT,7.5)
        canvas.setFillColor(colors.HexColor("#66758a"))
        canvas.drawString(18*mm,h-11.5*mm,doc.course_code+"  |  "+doc.course_name[:58])
        canvas.drawRightString(w-18*mm,h-11.5*mm,"STUDY TEXTBOOK")
    canvas.setStrokeColor(colors.HexColor("#d7e0eb"))
    canvas.line(18*mm,14*mm,w-18*mm,14*mm)
    canvas.setFont(FONT,7.5)
    canvas.setFillColor(colors.HexColor("#66758a"))
    canvas.drawString(18*mm,9*mm,BRAND)
    canvas.drawRightString(w-18*mm,9*mm,f"Page {doc.page}")
    canvas.restoreState()

def make_story_page(title, blocks, note=None):
    story=[para(title,"H1X"),HRFlowable(width="100%",thickness=.8,color=colors.HexColor("#91a8c2"),spaceAfter=8)]
    for heading,text in blocks:
        if heading: story.append(para(heading,"H2X"))
        if text: story.append(para(text,"BodyX"))
    if note: story.append(para(note,"CalloutX"))
    return story

def topic_questions(topic,parts,course_code):
    foundation,detail,worked,exam=parts
    return [
      ("In your own words, what is "+topic+"?", foundation),
      ("Explain the main idea behind "+topic+".", detail),
      ("Give an example or describe how "+topic+" is used.", worked),
      ("What steps should a student follow when answering a question on "+topic+"?", exam),
      ("State one mistake a beginner might make when studying "+topic+" and explain how to avoid it.", exam)
    ]

def build_questions(c):
    topics=c["topics"]; bank=[]
    templates=[
      ("Define {t} and state its importance.",0),
      ("Explain {t} as if you were teaching a classmate who is new to the subject.",1),
      ("Describe a practical example involving {t}.",2),
      ("Outline the steps or reasoning used when applying {t}.",2),
      ("Identify a common misunderstanding about {t} and correct it.",3),
      ("How is {t} connected to the wider course?",1),
      ("Give two key facts a student should remember about {t}.",3),
      ("Create a short examination answer on {t}.",0)
    ]
    i=0
    while len(bank)<100:
        t=topics[i%len(topics)]
        parts=c["lessons"][t]
        template,idx=templates[(i//len(topics))%len(templates)]
        answer=parts[idx]
        bank.append((template.format(t=t),answer,t))
        i+=1
    return bank

def front_pages(c):
    topics=c["topics"]
    p=[]
    p.append(("COVER",[
      para(c["name"],"CoverTitleX"),Spacer(1,9*mm),
      para(c["code"],"CoverSubX"),Spacer(1,4*mm),
      para("A plain-language university study textbook","CoverSubX"),Spacer(1,18*mm),
      para("Every topic explained • Guided examples • Revision questions • Answer explanations","CoverSubX"),
      Spacer(1,22*mm),para(BRAND,"CoverTitleX"),Spacer(1,8*mm),
      para("LASU FIRST SEMESTER STUDY HUB","CoverSubX"),
      Spacer(1,22*mm),para("Prepared as a learning aid. Check your lecturer's current outline, class notes and prescribed references before examinations.","SmallX")
    ]))
    p.append(("HOW TO USE THIS BOOK",make_story_page("How to use this textbook",[
      ("Start with the meaning","Every topic begins by explaining what the idea means in ordinary language. Read this first and make sure you can explain it without memorising the exact wording."),
      ("Move to the detailed explanation","The next section explains how the idea works, why it matters and how it connects to other topics. Pause when you meet a new term and write its meaning in your own words."),
      ("Follow the worked example","Do not jump straight to the answer. Read the question, identify what is given, follow each step and check the final result. For calculations, copy the units and show every important line."),
      ("Practise before checking the answer","Try the revision questions without looking at the explanation. Then compare your answer with the suggested answer and correct your notes."),
      ("Study actively","After each topic, close the book and explain the main idea aloud. If you cannot explain it simply, return to the relevant section.")
    ])))
    p.append(("STUDY METHOD",make_story_page("A practical study method",[
      ("Step 1 — Preview","Read the topic title and its learning goal. Ask yourself what you already know and what you need to understand."),
      ("Step 2 — Learn in small parts","Study one heading at a time. Underline definitions, write down formulas and identify the reason each step is performed."),
      ("Step 3 — Reproduce","Close the book and reproduce the explanation, diagram, program or calculation from memory. This reveals what you really understand."),
      ("Step 4 — Practise","Attempt the questions. For programming, run or trace code; for mathematics and science, show calculations; for practical courses, explain the procedure and safety points."),
      ("Step 5 — Review","Revisit difficult topics after one day, one week and before the examination. Keep a list of mistakes and practise those areas again.")
    ])))
    p.append(("COURSE ROADMAP",make_story_page("Course roadmap and topic checklist",[
      ("Topics in this course", "; ".join(f"{i+1}. {t}" for i,t in enumerate(topics))),
      ("What to do with the checklist","Tick a topic only when you can define it, explain it, give an example and answer a practice question without copying the book."),
      ("Suggested weekly target",f"Divide the {len(topics)} topics into manageable groups. Study a few topics each day, then reserve a separate session for revision and practice.")
    ])))
    note="Course outline caution: these chapters follow the topic list currently supplied for this study hub. They are not a substitute for a lecturer's updated syllabus or prescribed textbook."
    if c["code"]=="PHY 103":
        note+=" PHY 103 is marked provisional/elective in the study hub; confirm its exact content and assessment scope with the lecturer."
    p.append(("ACADEMIC NOTE",make_story_page("Important academic guidance",[
      ("Use this as a learning companion","The aim is to help you understand concepts in clear language, practise methods and prepare questions for class. It is not an official publication of Lagos State University."),
      ("Check course-specific instructions","Your lecturer may use a different notation, textbook definition, marking method or topic order. Where this book and the lecturer's instruction differ, follow the current official course guidance."),
      ("Use reliable references","For deeper study, consult prescribed textbooks, lecture slides, laboratory manuals and library resources. Do not cite this study guide as an official university source."),
      ("Learn the reasoning","Memorising a final answer is not enough. You should understand why a formula, rule, method or writing convention is used.")
    ],note)))
    return p

def lesson_page_blocks(topic,parts,role,idx):
    f,d,w,e=parts
    if role==0:
        return [( "What does this topic mean?",f),
                ("The idea in everyday language","Think of the topic as a tool for understanding or solving a particular kind of problem. The important point is not just the definition: it is what the idea helps you describe, calculate, classify or do."),
                ("Key understanding",clip_words(d,65))]
    if role==1:
        return [("Detailed explanation",d),
                ("Connect the parts","Break the explanation into smaller ideas. Identify the important terms, what each term means, and how the terms work together. Ask what would change if one part were missing."),
                ("Check your understanding","Explain the topic in two or three sentences without looking at the book. Then give one example that proves you understand it.")]
    if role==2:
        return [("Worked example or application",w),
                ("How to follow the example","First identify the task. Next list the information supplied. Choose the relevant rule or method, apply it one step at a time, and state the result in a complete sentence. Finally check that the result makes sense."),
                ("Why the method works",clip_words(d,85))]
    if role==3:
        return [("Examination guidance",e),
                ("A strong answer has four parts","Begin with a correct definition. Explain the principle in logical order. Add a relevant example, diagram, formula or calculation where appropriate. Finish by stating the result or significance."),
                ("Quick self-test",f"Without looking back, define {topic}, explain one important point and give one example.")]
    if role==4:
        return [("Topic explained another way",clip_words(f+" "+d,220)),
                ("Real-life connection",f"Look for a situation in school, at home, in a laboratory or in a digital system where {topic.lower()} is useful. Describe the situation, identify the relevant idea and explain what the idea helps you understand or achieve."),
                ("Remember",clip_words(e,55))]
    if role==5:
        return [("Guided practice",f"Question: Explain {topic} and show how it is used. Start by writing a definition. Then identify the main principle, describe the process and give an example."),
                ("Suggested answer",clip_words(f+" "+d+" "+w,220)),
                ("How to improve your answer","Use accurate terms, organise the steps and avoid writing unrelated facts. If a calculation is involved, show the formula, substitution, units and final answer.")]
    if role==6:
        return [("Common errors and how to avoid them",e),
                ("A correction routine","When you make a mistake, do not simply erase it. Write down what you thought, identify the incorrect step, state the correct rule and solve a similar example again."),
                ("Practice prompt",f"Write one question that a lecturer could ask about {topic}. Answer it using a definition, explanation and example.")]
    if role==7:
        return [("Revision summary",clip_words(f+" "+d,230)),
                ("Teach it back","Pretend a classmate missed the lecture. Explain the topic without reading. Use one example and invite the classmate to ask a question."),
                ("Memory cue",clip_words(e,65))]
    return [("Further application",clip_words(d+" "+w,225)),
            ("Compare and connect",f"Compare {topic} with a related topic from this course. State what they have in common, what makes them different and when each one is useful."),
            ("Short written exercise",f"In one paragraph, explain why a student of {c_name_placeholder if False else 'this course'} should understand {topic}.")]

def end_pages(c):
    all_topics="; ".join(c["topics"])
    return [
      ("FINAL REVISION PLAN",[
        ("Return to every topic","Use the topic checklist at the beginning of this book. Mark each topic as: understood, needs practice, or not yet understood. Spend most of your time on the last two groups."),
        ("Practise under time limits","Choose a group of questions and answer without checking the book. Afterwards, mark your work and rewrite weak answers."),
        ("Correct mistakes","Keep a correction notebook. For each error, record the question, the mistaken idea, the correct explanation and a similar question to try again.")
      ]),
      ("KEY TERMS AND LANGUAGE",[
        ("Build your own glossary","For each topic, select five important words. Write a short definition, a simple example and the topic where the word is used."),
        ("Explain unfamiliar words","When you meet a technical term, do not skip it. Look it up in the prescribed textbook or a reliable dictionary, then explain it in ordinary language."),
        ("Use the lecturer's notation","Keep a list of symbols, abbreviations, units and definitions used in class. Use the same notation in your examination answers.")
      ]),
      ("EXAM ANSWER CHECKLIST",[
        ("Before writing","Read the question twice. Circle the instruction word: define, explain, compare, calculate, describe, discuss or illustrate."),
        ("While writing","Answer the exact question. Arrange ideas in a logical order. Label diagrams and tables. Show calculations and units. Use examples only when they support the point."),
        ("Before submitting","Check spelling of technical terms, arithmetic, units, signs, numbering and whether every part of the question has been answered.")
      ]),
      ("PERSONAL REVISION NOTES",[
        ("Topics I understand well", "Write the topic names here and summarise each in one sentence."),
        ("Topics I must revisit","Write the difficult topic names, the part you do not understand and the question you will ask your lecturer or study group."),
        ("My next study session","Choose a realistic date and time. Set one clear goal, such as solving five problems or explaining three topics from memory.")
      ]),
      ("FINAL COURSE REVIEW",[
        ("The big picture","The topics in this course are connected. Do not study each heading as an isolated fact. Look for the principles that repeat, the methods that build on earlier ideas and the applications that join several topics together."),
        ("Final instruction","Use this book alongside class attendance, lecturer explanations, prescribed readings, practical work and regular revision. Understanding grows when you practise explaining and applying what you have learned.")
      ])
    ]

def build_one(c):
    code=c["code"]; name=c["name"]; topics=c["topics"]
    filename=re.sub(r"[^A-Za-z0-9]+","-",code+"-"+name).strip("-").lower()+".pdf"
    path=OUT/filename
    doc=SimpleDocTemplate(str(path),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=21*mm,bottomMargin=20*mm,title=f"{code} — {name}",author=BRAND,subject="Plain-language LASU first semester course textbook")
    doc.course_code=code;doc.course_name=name
    story=[]
    # Five front-matter pages.
    for title,content in front_pages(c):
        if title=="COVER":
            story.extend(content)
        else:
            story.extend(content)
        story.append(PageBreak())
    # Exactly seventy lesson pages, distributed across every listed topic.
    base=LESSON_PAGES//len(topics); extra=LESSON_PAGES%len(topics)
    for ti,topic in enumerate(topics):
        parts=c["lessons"][topic]
        n=base+(1 if ti<extra else 0)
        for page_no in range(n):
            role=page_no if page_no<8 else (4+(page_no-8)%4)
            blocks=lesson_page_blocks(topic,parts,role,ti)
            story.extend(make_story_page(f"{code} · Topic {ti+1}: {topic}",blocks,
                "Study instruction: read, explain the idea aloud, work through the example and attempt the self-test before moving on."))
            story.append(PageBreak())
    # 100 course-specific practice questions, with suggested answers and explanations.
    bank=build_questions(c)
    for pg in range(QUESTION_PAGES):
        items=bank[pg*5:(pg+1)*5]
        story.extend([para(f"{code} · Revision questions {pg*5+1}–{pg*5+len(items)}","H1X"),
                      para("Attempt each question before reading the suggested answer. Your lecturer may expect a different example or notation; follow the current class guidance.","SmallX"),
                      HRFlowable(width="100%",thickness=.8,color=colors.HexColor("#91a8c2"),spaceAfter=6)])
        for qi,(q,a,t) in enumerate(items,pg*5+1):
            story.append(para(f"{qi}. {q}","QuestionX"))
            story.append(para("Suggested answer: "+clip_words(a,72),"AnswerX"))
        story.append(PageBreak())
    for title,blocks in end_pages(c):
        story.extend(make_story_page(title,blocks))
        story.append(PageBreak())
    # Remove final page break so the file ends on the last intended page.
    if story and isinstance(story[-1],PageBreak): story.pop()
    doc.build(story,onFirstPage=page_header,onLaterPages=page_header)
    return {"course":code,"file":str(path),"bytes":path.stat().st_size,"topics":len(topics)}

def main():
    courses=load_data()
    if len(courses)!=12 or sum(len(c["topics"]) for c in courses)!=301:
        raise SystemExit("Course catalogue check failed")
    results=[build_one(c) for c in courses]
    zip_path=OUT/"LASU-First-Semester-12-Course-Textbooks.zip"
    with zipfile.ZipFile(zip_path,"w",zipfile.ZIP_DEFLATED) as z:
        for item in results:z.write(item["file"],arcname=Path(item["file"]).name)
    manifest={"brand":BRAND,"courses":results,"total_topics":sum(x["topics"] for x in results),"target_pages_per_course":TARGET_PAGES}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps({"books":results,"zip":str(zip_path),"total_topics":manifest["total_topics"]},indent=2))

if __name__=="__main__": main()
