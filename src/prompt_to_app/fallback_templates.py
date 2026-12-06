"""Small, deterministic offline templates, not arbitrary AI generation."""
import re


def fallback_name(prompt: str) -> str:
    text = prompt.casefold()
    for pattern, name in [
        (r"\bcalculator\b", "calculator"),
        (r"\bexpense tracker\b", "expense-tracker"),
        (r"\bstudy planner\b", "study-planner"),
        (r"\bnotes?\b", "notes"),
        (r"\bhabit\b", "habit-tracker"),
    ]:
        if re.search(pattern, text):
            return name
    return "generated-app"


CSS = """*{box-sizing:border-box}body{font-family:system-ui,sans-serif;background:#f4f6fa;color:#172033;margin:0;padding:24px}main{max-width:640px;margin:40px auto;background:white;border-radius:16px;padding:24px}label{display:block;margin-top:12px}input,select,button{font:inherit;padding:10px;border-radius:6px;border:1px solid #abb4c4;max-width:100%}input:not([type=checkbox]),select{width:100%}button{margin:8px 0;cursor:pointer}li{margin:10px 0;overflow-wrap:anywhere}output{display:block;font-weight:bold;margin:16px 0}small{display:block;color:#555}"""


def template_files(name: str) -> dict[str, str] | None:
    if name == "calculator":
        title = "Calculator"
        body = """<form id="form"><label for="a">First number</label><input id="a" type="number" step="any" required><label for="op">Operation</label><select id="op"><option value="+">Add</option><option value="-">Subtract</option><option value="*">Multiply</option><option value="/">Divide</option></select><label for="b">Second number</label><input id="b" type="number" step="any" required><button>Calculate</button></form><output id="result" aria-live="polite"></output>"""
        js = """const form=document.querySelector('#form'),out=document.querySelector('#result');
form.addEventListener('submit',e=>{e.preventDefault();const a=Number(form.querySelector('#a').value),b=Number(form.querySelector('#b').value),op=form.querySelector('#op').value;
if(op==='/'&&b===0){out.textContent='Cannot divide by zero';return;}const result=({'+':()=>a+b,'-':()=>a-b,'*':()=>a*b,'/':()=>a/b})[op]();out.textContent=Number.isFinite(result)?String(result):'Result out of range';});"""
    elif name in {"notes", "expense-tracker", "study-planner"}:
        title, label, extra = {
            "notes": ("Notes", "Note", ""),
            "expense-tracker": ("Expense Tracker", "Description", '<label for="amount">Amount</label><input id="amount" type="number" min="0.01" max="1000000000" step="0.01" required>'),
            "study-planner": ("Study Planner", "Task", '<label for="date">Due date</label><input id="date" type="date" required>'),
        }[name]
        body = f'<form id="form"><label for="text">{label}</label><input id="text" maxlength="500" required>{extra}<button>Add</button></form><ul id="items"></ul><output id="total" aria-live="polite"></output>'
        js = f"const kind={name!r};" + """
const form=document.querySelector('#form'),list=document.querySelector('#items'),total=document.querySelector('#total'),key='buildpilot-'+kind;
let items=[];try{const saved=JSON.parse(localStorage.getItem(key)||'[]');if(Array.isArray(saved))items=saved;}catch{}
function persist(){localStorage.setItem(key,JSON.stringify(items));}
function render(){list.replaceChildren();for(const item of items){
 const li=document.createElement('li');
 if(kind==='study-planner'){const check=document.createElement('input');check.type='checkbox';check.checked=item.done;check.setAttribute('aria-label','Complete '+item.text);check.onchange=()=>{item.done=check.checked;persist();render();};li.append(check);}
 const text=document.createElement('span');text.textContent=item.text+(kind==='expense-tracker'?' — '+(item.cents/100).toFixed(2):kind==='study-planner'?' — '+item.date:'');li.append(text);
 const del=document.createElement('button');del.textContent='Delete';del.setAttribute('aria-label','Delete '+item.text);del.onclick=()=>{items=items.filter(x=>x.id!==item.id);persist();render();};li.append(' ',del);list.append(li);}
 total.textContent=kind==='expense-tracker'?'Total: '+(items.reduce((sum,x)=>sum+x.cents,0)/100).toFixed(2):kind==='study-planner'?items.filter(x=>x.done).length+' of '+items.length+' completed':'Notes: '+items.length;}
form.onsubmit=e=>{e.preventDefault();const text=document.querySelector('#text').value.trim();if(!text)return;const item={id:crypto.randomUUID(),text,done:false};if(kind==='expense-tracker')item.cents=Math.round(Number(document.querySelector('#amount').value)*100);if(kind==='study-planner')item.date=document.querySelector('#date').value;items.push(item);persist();form.reset();render();};render();
"""
    else:
        return None
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><link rel="stylesheet" href="style.css"></head><body><main><h1>{title}</h1><small>Offline starter template; custom requirements may need model generation.</small>{body}</main><script type="module" src="app.js"></script></body></html>"""
    return {"index.html": html, "style.css": CSS, "app.js": js}
