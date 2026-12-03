"""Portable, category-specific presentation for demos and verified site drafts."""

CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:2rem}
body{--ink:#182a46;--paper:#fbfcff;--soft:#e8efff;--brand:#173bb7;--pop:#dde884;margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
body.barber{--ink:#152a31;--paper:#fafcfb;--soft:#edf2ef;--brand:#18323d;--pop:#d7ad8d}
body.beauty{--ink:#352637;--paper:#f9f4f8;--soft:#e7daf1;--brand:#563249;--pop:#c8d9cc}
body.generic{--brand:#1f4d5c;--soft:#e7f1f2;--pop:#bedcde}
body.dental{--ink:#173d39;--brand:#14675e;--soft:#e3f2ed;--paper:#fcfefb;--pop:#c2dcd0}
body.veterinary{--ink:#3e3b23;--brand:#63541e;--soft:#f2edce;--paper:#fffef8;--pop:#d9d8a5}
body.wholesale{--ink:#1c2d4a;--brand:#244080;--soft:#e8edf7;--paper:#fafbfe;--pop:#d0dcf1}
body.clinic{--ink:#20394f;--brand:#315980;--soft:#e8f0f7;--paper:#fcfdff;--pop:#c6d9eb}
button,input,select{font:inherit}button,a,input,select{touch-action:manipulation}
a{color:inherit}a,button{-webkit-tap-highlight-color:transparent}
a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #986500;outline-offset:4px}
button:disabled{cursor:not-allowed;opacity:.42}button{cursor:pointer}button:disabled:hover{transform:none}
.skip{position:absolute;left:-9999px}.skip:focus{left:1rem;top:1rem;z-index:20;background:white;padding:1rem}
.demo-note{background:var(--brand);color:white;font-size:.78rem;text-align:center;padding:.6rem 1rem;margin:0}
.shell{width:min(1180px,calc(100% - 3rem));margin:auto}
.topbar{display:flex;justify-content:space-between;align-items:center;gap:1.4rem;padding:1.5rem 0;border-bottom:1px solid #bcc8d066}
.brand{font:bold 1.15rem/1.2 "Trebuchet MS",sans-serif;text-decoration:none;max-width:24rem;overflow-wrap:anywhere}
.brand span{display:block;font-size:.75rem;font-weight:400;opacity:.7;margin-top:.3rem}
.nav{display:flex;gap:1.5rem;align-items:center;flex-wrap:wrap}.nav a{text-decoration:none;font-size:.88rem}.nav .nav-book{border-bottom:2px solid var(--brand);padding:.25rem 0}
.hero{display:grid;grid-template-columns:1.13fr 1fr;gap:3rem;align-items:center;padding:4.4rem 0 4rem}
.hero h1{font:500 clamp(3rem,5.6vw,5.5rem)/1.02 "Trebuchet MS",sans-serif;letter-spacing:-.065em;margin:0 0 1.5rem;overflow-wrap:anywhere;max-width:13ch}
.hero .intro{font-size:1.08rem;max-width:42ch;opacity:.85}.location{display:flex;gap:.55rem;align-items:center;font-size:.85rem;margin-bottom:1.5rem}
.location:before{content:"";width:8px;height:8px;border:2px solid var(--brand);border-radius:50%}
.cta{display:flex;gap:.75rem;flex-wrap:wrap;margin:1.8rem 0 0;align-items:center}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:.65rem;min-height:48px;padding:.8rem 1.35rem;border-radius:6px;background:var(--brand);border:1px solid var(--brand);color:#fff;text-decoration:none;font-weight:600;font-size:.9rem;text-align:center}
.btn.alt{background:transparent;color:var(--brand)}.btn.quiet{padding:.5rem .75rem;min-height:42px;background:transparent;color:var(--brand);border-color:#b2bcc5}
.hero-art{min-height:440px;position:relative;background:var(--soft);border-radius:46% 46% 7px 7px;overflow:hidden;isolation:isolate}
.hero-art:before{content:"";position:absolute;width:80%;height:80%;left:10%;top:10%;border:1px solid var(--brand);border-radius:50%;opacity:.18}
.art-caption{position:absolute;bottom:1.3rem;left:1.5rem;right:1.5rem;display:flex;justify-content:space-between;align-items:center;gap:.5rem;font-size:.75rem;color:var(--brand)}
.plate{position:absolute;left:17%;top:15%;width:66%;aspect-ratio:1;border-radius:50%;background:repeating-radial-gradient(circle,#fff 0 5%,#dbe2f3 5.5% 6%,#fff 6.5% 9%);box-shadow:10px 22px 35px #1c369b24;transform:rotate(-12deg)}
.plate:before{content:"";position:absolute;inset:23%;border-radius:48% 55% 42% 46%;background:#dd9360;box-shadow:inset 8px -12px 0 #bf7145}
.plate:after{content:"";position:absolute;inset:21% 30% 47% 25%;border-radius:80% 12% 75% 15%;background:#567c49;transform:rotate(-35deg);box-shadow:42px 25px 0 -3px #769550,-3px 47px 0 -7px #c7d38d}
.lemon{position:absolute;right:5%;top:10%;width:85px;height:85px;background:var(--pop);border-radius:50%;border:10px solid #eff4c5;transform:rotate(-20deg);box-shadow:0 8px 20px #1c369b15}
.barber .hero{padding-top:3rem}.barber .hero h1{font-family:Georgia,serif;letter-spacing:-.055em}.barber .hero-art{background:var(--brand);border-radius:5px;min-height:470px}
.barber .hero-art:before{inset:8% 14%;width:auto;height:auto;border-radius:46% 46% 0 0;border-color:var(--pop);opacity:.55}
.barber .art-caption{color:var(--pop)}.scissors{position:absolute;inset:20% 15%;transform:rotate(-18deg)}
.scissors:before,.scissors:after{content:"";position:absolute;left:48%;top:8%;width:11px;height:77%;background:linear-gradient(90deg,#c5d1d3,#f8ffff,#81989c);border-radius:70% 70% 8px 8px;transform:rotate(28deg);transform-origin:50% 48%}
.scissors:after{transform:rotate(-28deg)}.loop{position:absolute;top:65%;left:20%;height:65px;width:54px;border:8px solid var(--pop);border-radius:50%}.loop.two{left:61%}
.beauty .hero h1{font-family:Georgia,serif;font-weight:400;letter-spacing:-.055em}.beauty .hero-art{border-radius:45% 45% 45% 4px;background:var(--soft)}
.petal{position:absolute;left:23%;top:20%;height:55%;width:54%;background:#c393ae;border-radius:90% 10% 75% 25%;transform:rotate(-15deg);box-shadow:28px 35px 0 -8px #b8cbbf}
.petal:before{content:"";position:absolute;inset:10% 42% 10% 45%;border-left:1px solid #fff8;transform:rotate(25deg)}
.bottle{position:absolute;width:80px;height:142px;left:43%;top:40%;border-radius:12px 12px 18px 18px;background:#fff9;box-shadow:0 10px 20px #56324922;border:1px solid white}
.bottle:before{content:"";position:absolute;width:34px;height:36px;left:22px;top:-35px;background:var(--brand);border-radius:5px 5px 0 0}.bottle:after{content:"";position:absolute;inset:50px 15px;border-top:1px solid var(--brand);border-bottom:1px solid var(--brand)}
.generic .hero-art{border-radius:8px;background:var(--soft)}.generic .petal{background:var(--brand);border-radius:20%;transform:rotate(-20deg)}
.site-mark{position:absolute;inset:23% 14% 27%;background:#fff;border:1px solid var(--brand);border-radius:12px;box-shadow:14px 20px 0 var(--pop);transform:rotate(-8deg)}.site-mark:before{content:"";position:absolute;inset:15% 10% 66%;border-bottom:1px solid var(--brand)}.site-mark:after{content:"";position:absolute;left:12%;top:45%;width:46%;height:25%;background:var(--brand);border-radius:4px;box-shadow:94px 0 0 var(--pop)}
.tooth{position:absolute;left:32%;top:24%;width:36%;height:48%;background:white;border-radius:40% 40% 26% 26%;box-shadow:12px 18px 0 var(--pop);transform:rotate(-12deg)}.tooth:before{content:"";position:absolute;left:42%;bottom:-2px;width:20%;height:35%;border-radius:50% 50% 0 0;background:var(--soft)}
.paw{position:absolute;left:34%;top:42%;width:34%;height:27%;background:var(--brand);border-radius:55% 55% 36% 36%;transform:rotate(-15deg)}.paw:before,.paw:after{content:"";position:absolute;left:-20%;top:-46%;width:32%;height:50%;background:var(--brand);border-radius:50%;box-shadow:60px -22px 0 var(--brand)}.paw:after{left:62%;top:-48%;box-shadow:48px 28px 0 var(--brand)}
.boxes{position:absolute;left:22%;top:32%;width:41%;height:35%;background:var(--brand);border:1px solid var(--paper);transform:skewY(-8deg);box-shadow:100px 24px 0 -18px var(--pop)}.boxes:before{content:"";position:absolute;width:14%;height:100%;left:42%;background:var(--pop)}.boxes:after{content:"";position:absolute;width:28%;height:2px;left:10%;bottom:20%;background:white}
.cross{position:absolute;left:41%;top:25%;height:45%;width:17%;background:white;border-radius:8px;filter:drop-shadow(10px 15px 0 var(--pop));transform:rotate(-10deg)}.cross:before{content:"";position:absolute;left:-75%;top:32%;width:250%;height:36%;background:white;border-radius:8px}
.section{padding:4rem 0;border-top:1px solid #bdc7cc66}.section-head{display:flex;align-items:flex-end;justify-content:space-between;gap:2rem;margin-bottom:2rem}
h2{font:500 clamp(1.8rem,3vw,2.8rem)/1.15 "Trebuchet MS",sans-serif;letter-spacing:-.04em;margin:0 0 .7rem}h3{font-size:1.15rem;line-height:1.3;margin:0 0 .65rem}
.section-head p{max-width:48ch;margin:.5rem 0 0;font-size:.94rem;opacity:.75}.section-head .fine{max-width:30ch;font-size:.8rem}
.services{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1.25rem}.service{border-top:2px solid var(--brand);padding:1.3rem 0 1.5rem}.service p{font-size:.9rem;max-width:35ch;opacity:.8}.service small{color:var(--brand);font-weight:600}
.service .btn{margin-top:1rem}.beauty .service{border-top:0;background:var(--soft);padding:1.7rem;border-radius:24px 24px 24px 5px}.barber .service{border-top-color:var(--pop)}
.booking-layout{display:grid;grid-template-columns:1fr 1fr;gap:3rem;align-items:start}.booking-panel{background:#fff;border:1px solid #bdc7cc;padding:1.8rem;border-radius:12px;box-shadow:0 12px 50px #14243b09}
.field{display:grid;gap:.35rem;margin-bottom:1rem;font-size:.85rem;font-weight:600}.field input,.field select{width:100%;min-width:0;min-height:46px;border:1px solid #a1adb7;border-radius:5px;padding:.65rem .8rem;background:#fff;color:var(--ink)}
.field-pair{display:grid;grid-template-columns:1fr 1fr;gap:1rem}.slots{display:flex;flex-wrap:wrap;gap:.55rem;margin:.5rem 0 1.3rem}.slot{background:white;color:var(--ink);border:1px solid #a1adb7;border-radius:5px;padding:.55rem .8rem;min-height:44px}.slot[aria-pressed=true]{background:var(--brand);color:white;border-color:var(--brand)}
.field-label{font-size:.85rem;font-weight:600;margin:0 0 .4rem}.fine{font-size:.8rem;line-height:1.5;opacity:.75}.status{padding:1rem;background:var(--soft);border-left:3px solid var(--brand);border-radius:4px;margin:1rem 0 0;overflow-wrap:anywhere}.status:empty{display:none}
.flow-list{padding:0;list-style:none;counter-reset:steps}.flow-list li{counter-increment:steps;position:relative;padding:.7rem 0 1.1rem 3rem;border-bottom:1px solid #bdc7cc66}.flow-list li:before{content:counter(steps);position:absolute;left:0;top:.75rem;width:30px;height:30px;border:1px solid var(--brand);border-radius:50%;text-align:center;font-size:.85rem;line-height:28px}.flow-list p{margin:.25rem 0 0;font-size:.9rem;opacity:.8}
.chat-shell{border:1px solid #b6c6bd;border-radius:18px;overflow:hidden;background:#eef3ef}.chat-head{background:#174e3c;color:white;padding:1rem 1.2rem}.chat-head strong{display:block}.chat-head small{font-size:.75rem;opacity:.8}.messages{padding:1.2rem;display:grid;gap:.8rem;max-height:370px;overflow:auto;min-height:180px}.bubble{padding:.8rem 1rem;background:white;border-radius:0 12px 12px;max-width:90%;font-size:.9rem;white-space:pre-line;box-shadow:0 1px 2px #173c2520}.bubble.user{justify-self:end;background:#d9eddb;border-radius:12px 0 12px 12px}.chat-actions{display:flex;flex-wrap:wrap;gap:.5rem;padding:0 1.2rem 1.2rem}.chat-actions button{background:white;border:1px solid #759582;color:#174e3c;border-radius:8px;min-height:44px;padding:.55rem .8rem;font-size:.85rem}
.appointment{padding:1rem 0;border-bottom:1px solid #bdc7cc66}.appointment strong,.appointment small{display:block}.appointment .btn{margin-top:.6rem}.empty{padding:1.3rem 0;color:#52616c;font-size:.9rem}
.contact-strip{display:flex;justify-content:space-between;align-items:center;gap:2rem;padding:2.5rem;background:var(--soft);border-radius:8px}.contact-strip p{max-width:46ch;margin:0}.footer{padding:2.5rem 0;font-size:.8rem;color:var(--ink);opacity:.8}.footer-inner{display:flex;justify-content:space-between;gap:2rem;flex-wrap:wrap}.footer p{max-width:70ch;margin:0}
.eksik{display:inline-block;background:#fff4d4;color:#644b00;border:1px dashed #987619;border-radius:4px;padding:.15rem .45rem;font-size:.8rem}.site-preview main{display:grid;grid-template-columns:1.1fr .9fr;gap:1.5rem}.site-preview main section{border-top:1px solid #bdc7cc;padding:1.5rem 0;overflow-wrap:anywhere}.site-preview main h2{font-size:1.5rem}.site-preview main section:first-child{grid-row:span 2}.site-preview main .btn{margin:.3rem .4rem .3rem 0}.site-preview ul{padding-left:1.2rem}.site-preview footer{margin-top:2rem;border-top:1px solid #bdc7cc}
[hidden]{display:none!important}
@media(max-width:800px){.shell{width:calc(100% - 2rem)}.hero{gap:2rem;padding:2.8rem 0;grid-template-columns:1fr 1fr}.hero h1{font-size:clamp(2.4rem,6.8vw,4rem)}.hero-art,.barber .hero-art{min-height:330px}.services{gap:1rem}.booking-layout{gap:1.5rem}.nav{gap:1rem}.section{padding:3rem 0}.site-preview main{gap:1rem}}
@media(max-width:580px){.topbar{align-items:flex-start;padding:1.1rem 0;gap:1rem}.brand{font-size:1rem;max-width:55%}.nav{gap:.5rem 1rem;justify-content:flex-end;max-width:45%}.nav a{font-size:.78rem}.nav a:first-child{display:none}.hero{grid-template-columns:1fr;padding:2rem 0;gap:1.8rem}.hero h1{max-width:17ch;font-size:clamp(2.7rem,11vw,4.5rem)}.hero .intro{font-size:1rem}.hero-art,.barber .hero-art{min-height:320px;max-width:400px;width:100%;margin:auto}.hero-art{border-radius:40% 40% 7px 7px}.hero-copy .location{margin-bottom:1rem}.services,.booking-layout,.site-preview main{grid-template-columns:1fr}.service{padding:1.2rem 0}.beauty .service{padding:1.4rem}.section-head{display:block}.section-head .fine{max-width:none}.booking-panel{padding:1.2rem}.field-pair{grid-template-columns:1fr;gap:0}.contact-strip{display:block;padding:1.5rem}.contact-strip .btn{margin-top:1rem}.section{padding:2.5rem 0}.chat-shell{min-width:0}.site-preview main section:first-child{grid-row:auto}.art-caption{font-size:.7rem}.demo-note{font-size:.72rem}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*:before,*:after{animation:none!important;transition:none!important}}
"""


def artwork(template: str) -> str:
    if template == "restaurant":
        shapes = '<span class="plate"></span><span class="lemon"></span>'
        caption = "Bir masa etrafında"
    elif template == "barber":
        shapes = '<span class="scissors"><span class="loop"></span><span class="loop two"></span></span>'
        caption = "İncelikle, her ayrıntıda"
    elif template == "beauty":
        shapes = '<span class="petal"></span><span class="bottle"></span>'
        caption = "Kendinize ayırdığınız zaman"
    else:
        cls, caption = {
            "dental": ("tooth", "Özenli bir ilk adım"),
            "veterinary": ("paw", "Küçük dostlarımız için"),
            "wholesale": ("boxes", "İşinizin akışı kolaylaşsın"),
            "clinic": ("cross", "İletişim, kolayca"),
        }.get(template, ("site-mark", "Her bilgi yerli yerinde"))
        shapes = f'<span class="{cls}"></span>'
    return (f'<div class="hero-art" aria-hidden="true">{shapes}'
            f'<div class="art-caption"><span>{caption}</span><span>Özgün tasarım</span></div></div>')
