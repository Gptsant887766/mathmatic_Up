"""Idempotent seeding of modules, topics, the formula bank and the default student profile."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import curriculum as C
from app.db import session_scope
from app.models import FormulaNote, Module, Student, Topic
from app.services import DEFAULT_PROFILE, DEFAULT_SCHEDULE

log = logging.getLogger("uptgt.seed")


def seed(s: Session) -> None:
    for i, (code, name, units) in enumerate(C.MODULES):
        m = s.get(Module, code) or Module(code=code)
        m.name, m.official_units, m.sort_order = name, units, i
        s.add(m)
    s.flush()
    counters: dict[str, int] = {}
    for code, mod, name, unit, subs, official, note in C.TOPICS:
        counters[mod] = counters.get(mod, 0) + 1
        t = s.get(Topic, code) or Topic(code=code)
        t.module_code, t.name, t.official_unit, t.subtopics, t.in_official_syllabus, t.note = mod, name, unit, subs, official, note
        t.sort_order = counters[mod]
        s.add(t)
    s.flush()
    existing = {(f.topic_code, f.title, f.formula) for f in s.scalars(select(FormulaNote).where(FormulaNote.source == "seed")).all()}
    for topic, items in C.FORMULAS.items():
        for title, formula, expl in items:
            if (topic, title, formula) not in existing:
                s.add(FormulaNote(student_id=None, topic_code=topic, title=title, formula=formula, explanation=expl, source="seed"))
    if s.scalar(select(Student).where(Student.slug == DEFAULT_PROFILE["slug"])) is None:
        s.add(Student(**DEFAULT_PROFILE, schedule=DEFAULT_SCHEDULE))
    s.flush()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with session_scope() as s:
        seed(s)
    log.info("Seed complete")


if __name__ == "__main__":
    main()
