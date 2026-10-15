FUNCTIONS = {
 "F1": ("Knowledge development", ["Public R&D or testing capacity exists for the technology",
        "Local data on resource/performance is available", "Universities run relevant programmes"]),
 "F2": ("Knowledge diffusion & networks", ["Industry-research-government platforms exist",
        "Regional/international partnerships are active", "Demonstration results are shared openly"]),
 "F3": ("Market formation", ["Tariffs/procurement create demand", "Standards & certification exist",
        "Grid/market rules allow new entrants"]),
 "F4": ("Entrepreneurial experimentation", ["Local firms install/service the technology",
        "Pilots or sandboxes exist", "Start-up support targets this sector"]),
 "F5": ("Guidance of the search", ["NDC/LT-LEDS set sector targets", "A technology roadmap or TNA/TAP exists",
        "Policy is stable and predictable"]),
 "F6": ("Resource mobilisation", ["Affordable finance is accessible", "Skilled workforce is available",
        "Enabling infrastructure exists"]),
 "F7": ("Legitimacy & overcoming resistance", ["Public acceptance is high",
        "Incumbent interests do not block change", "Champions exist in government"]),
}
PORTFOLIO = ["Knowledge","Funding & resources","Collective agency","Coordination","Experimentation",
             "Cross-fertilisation","Synergies","Intermediation","Skills & training"]
# function -> portfolio levers most relevant
LEVERS = {"F1":["Knowledge","Skills & training"],"F2":["Cross-fertilisation","Intermediation","Synergies"],
 "F3":["Coordination","Funding & resources"],"F4":["Experimentation","Intermediation"],
 "F5":["Coordination","Collective agency"],"F6":["Funding & resources","Skills & training"],
 "F7":["Collective agency","Synergies"]}
INSTRUMENTS = {"F1":"Programme: applied R&D and data collection","F2":"Service: innovation platform / cluster",
 "F3":"Instrument: tariff, auction or procurement scheme + standards","F4":"Project: pilot / regulatory sandbox",
 "F5":"Strategy: sector technology roadmap linked to NDC","F6":"Investment: blended-finance facility + skills programme",
 "F7":"Process: stakeholder dialogue & champion network"}
SECTORS = {
 "energy_storage":("Energy storage (solar PV & battery)","Enables variable renewables and access; high replication in LDCs/SIDS."),
 "agri_water":("Agriculture & water","Core to adaptation and food security; large share of NDC adaptation needs."),
 "buildings":("Buildings & infrastructure","Long-lived assets; lock-in avoidance; resilience co-benefits."),
 "industry":("Cement/steel/chemicals","Hard-to-abate emissions; needs innovation beyond deployment."),
 "ews":("Early warning systems","Early Warnings for All; high benefit-cost for vulnerable countries."),
 "transport":("Transport","Fast-growing emissions; e-mobility and public transport leapfrogging."),
}
MAX_HIGH = 2
