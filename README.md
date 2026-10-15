# NSI: National Systems of Innovation (UNFCCC TEC)

A knowledge base and assessment tool for the TEC work on **national systems of innovation (NSI)**.
It puts the TEC mapping approach, as presented at TEC 33 with the EC JRC in Bonn in September 2026, into practice.

Maintainer: Dietram Oppelt (TEC member, NDE Germany)

## Structure
```
knowledge-base/   Mandate and timeline, framework, lessons from the earlier tool, open decisions
tool/nsi_tool/    Python CLI: country/sector NSI diagnostic -> Catalyst Action Plan (Markdown/JSON)
examples/         Gambia energy storage mock test (from the March 2026 tool assessment)
sources/          TEC 33 guidance PDF + text, activity-group notes, tool assessment (docx)
tests/            Smoke tests
```

## Quick start
```bash
cd tool
python -m nsi_tool assess --input ../examples/gambia_energy_storage.json --out ../examples/gambia_plan.md
python -m nsi_tool interactive        # guided questionnaire
python -m nsi_tool framework          # print functions, portfolio elements, sectors
```
You only need Python 3.9 or later; the tool has no other dependencies.

## Design principles (from the lessons of the earlier tool)
- The tool **supports** country ownership, NDE validation and CTCN review. It does not replace them.
- The guidance lives on the tool's own screens: limit "High" to 2 functions, and each sector shows why it was chosen.
- Outputs can be downloaded and shared (Markdown/JSON), and they show which answers each recommendation comes from.
- The design is portfolio-oriented, following the JRC transformative-innovation framing. It does not prescribe one fix.
- AI drafting is an optional later layer on top of this structured diagnostic. See `knowledge-base/04-roadmap.md`.
