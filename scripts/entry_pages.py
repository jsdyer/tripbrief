from html import escape
import json
from xml.etree import ElementTree as ET

IRCC="https://www.canada.ca/en/immigration-refugees-citizenship/services/visit-canada/check-visa-eta.html"
FOOD="https://inspection.canada.ca/en/food-safety-consumers/bring-food-personal-use"
AIRS="https://inspection.canada.ca/en/importing-food-plants-animals/airs"
AUTO="https://tc.canada.ca/en/road-transportation/importing-vehicle"


def link(url,title):
    return f'<a href="{escape(url,quote=True)}">{escape(title)}</a>'


def publish_entry_pages(stage,tool,capture):
    info=json.loads((stage/"data/entry-requirements.json").read_text())
    directory=stage/"entry";directory.mkdir()
    base="https://coolcode.ca"+tool["url"]
    hosted=tool["source"]=="https://github.com/jsdyer/"+tool["id"] and tool["id"]!="coolcode-tool-template"
    routes=[""];sources={c["code"]:c for c in capture["countries"]}
    def page(route,title,description,body):
        target=stage/route;target.mkdir(exist_ok=True)
        relative="../"*len(route.strip("/").split("/"))
        canonical=f'<link rel="canonical" href="{base+route}">' if hosted else ""
        html=f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · Trip Brief</title><meta name="description" content="{escape(description,quote=True)}">{canonical}<meta name="theme-color" content="#3b2850"><link rel="icon" type="image/svg+xml" href="{relative}trip.svg"><link rel="stylesheet" href="{relative}style.css?v=2"></head><body class="entry"><header class="top"><a href="{relative}" class="brand"><img src="{relative}trip.svg" alt="" width="44" height="44">Trip Brief</a><a href="{relative}entry/">Entry guide</a></header><main><h1>{escape(title)}</h1><p>{escape(description)}</p>{body}</main><footer><a href="https://coolcode.ca/">CoolCode.ca</a></footer></body></html>'''
        (target/"index.html").write_text(html,encoding="utf8");routes.append(route)
    profile_links=[]
    for profile in info["profiles"]:
        code=profile["code"];slug=profile["source"].rsplit("/",1)[-1];name=profile["name"]
        if code not in sources or sources[code]["url"]!=profile["source"]:
            raise ValueError("Review the destination identity")
        profile_links.append(link("./"+slug+"/",name))
        body=f'''<section class="workspace"><h2>Passport validity</h2><p>{escape(profile["passport"])}</p><h2>Tourist visa and length of stay</h2><p>{escape(profile["visit"])}</p>
<p>Global Affairs Canada last updated the destination page {escape(profile["advisory_updated"])}. Trip Brief checked its entry section {escape(info["checked_at"])}.</p>
<p>{link(profile["source"]+"#entryexit","Open the current entry and exit requirements for "+name)}. Check the live rules for transit, other passport types, work or study.</p></section>
<section class="workspace"><h2>Plan the return to Canada</h2><p>IRCC’s entry questionnaire uses citizenship, status, travel document and means of travel. A return trip can involve different documents for citizens, permanent residents and visitors.</p>
<p>{link(IRCC,"Check documents for entry to Canada")} · {link("../","Find food and vehicle import guidance")}</p>
<p>{link("../../?destination="+code+"#detail","Open "+name+" in my trip planner")}</p></section>'''
        page("entry/"+slug+"/",f"{name} entry requirements for Canadian tourists","Passport and short-stay visa guidance for a traveller using a regular Canadian passport.",body)
    names="".join("<li>"+link(c["url"]+"#entryexit",c["name"])+"</li>" for c in capture["countries"])
    body=f'''<section class="workspace"><h2>Reviewed tourist entry summaries</h2><p>{' · '.join(profile_links)}</p><p>These dated summaries cover ordinary Canadian passports for tourism. Open the destination’s live entry section to check a particular trip.</p></section>
<section class="workspace"><h2>Entering Canada</h2><p>{link(IRCC,"Check Canadian entry documents with IRCC")}. Have your citizenship or Canadian status, passport type and travel method ready.</p><h2>Bringing food or a vehicle</h2>
<p>{link(FOOD,"Read CFIA’s personal-use food rules")}. For a specific item, use {link(AIRS,"the Automated Import Reference System")} with its product, origin, destination and intended use. Declare food to the border officer.</p>
<p>{link(AUTO,"Check Transport Canada vehicle import requirements")}. Choose the official route for your vehicle’s origin and whether the import is temporary or permanent.</p></section>
<section class="workspace"><h2>All official destination entry sections</h2><p>{len(sources)} destinations in the advisory index checked {escape(capture["checked_at"])}.</p><ul class="entry-directory">{names}</ul></section>'''
    page("entry/","Destination entry requirements and returning to Canada","Find official passport and visa guidance for each destination, Canadian entry documents and personal import rules.",body)
    if hosted:
        listing=ET.Element("urlset",xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
        for route in routes:ET.SubElement(ET.SubElement(listing,"url"),"loc").text=base+route
        ET.ElementTree(listing).write(stage/"sitemap.xml",encoding="utf8",xml_declaration=True)
