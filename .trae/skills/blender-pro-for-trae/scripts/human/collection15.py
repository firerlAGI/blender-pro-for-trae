# SPDX-License-Identifier: GPL-3.0-or-later
"""Adult appearance recipes. No remote assets or network requests."""
import numpy as np

HAIR={'copper':(.26,.055,.016),'honey':(.42,.245,.092),'ash':(.096,.074,.055)}
TONES={'sienna':(1,1,1),'porcelain':(1.46,1.64,1.81),'golden':(1.09,1.22,1.06),
       'umber':(.48,.42,.39),'cocoa':(.285,.237,.235),'rose':(1.31,1.28,1.42)}
EYES={'brown':(.073,.031,.014),'hazel':(.142,.107,.037),'slate':(.044,.112,.152),'jade':(.052,.106,.071)}
COLORS={
 'ivory':[(.77,.70,.55),(.081,.056,.04),(.14,.075,.035),(.45,.186,.035),(.75,.68,.55)],
 'rust':[(.48,.087,.033),(.057,.042,.038),(.066,.021,.016),(.86,.48,.19),(.76,.69,.56)],
 'iris':[(.24,.17,.48),(.039,.028,.084),(.066,.039,.14),(.76,.6,.94),(.8,.76,.84)],
 'ice':[(.30,.53,.66),(.02,.052,.086),(.021,.065,.131),(.93,.87,.75),(.65,.76,.82)],
 'pine':[(.024,.10,.075),(.05,.042,.026),(.018,.038,.031),(.83,.59,.24),(.71,.66,.53)],
 'lemon':[(.83,.47,.045),(.037,.031,.026),(.109,.045,.014),(.99,.87,.52),(.78,.73,.58)]}
FRAMES={'compact':[.24,.14,.40,.22],'tall':[.11,.22,.21,.46],'solid':[.68,.21,.07,.04]}
STYLES=('crop','bun','bob','buzz','wave','pony')
OUTFITS=('jacket','knit','sailor','collegiate','utility')
# Eye-centred adult source blends, explicit fine edits and local sculpt weights.
FACES={
 'arc':([.02,.01,.90,.07],dict(chin_width=-.42,chin_length=-.30,bridge=-.14,brow_up=.19,cheeks=.36,nose_width=.02,lip_width=.01),dict(lid_open=.08,lid_crease=.03,lip_seal=.76,cheek_pad=.86,smile=.56,lip_volume=.38,jaw_line=.28)),
 'ridge':([.08,.91,.005,.005],dict(chin_width=.59,chin_length=.34,bridge=.56,chin_forward=.43,brow_up=-.25,nose_width=.19,tip_up=-.33,lip_width=.35),dict(lid_open=-.28,lip_seal=.55,cheek_pad=-.43,smile=.05,lip_volume=-.16,jaw_line=.98,temple=.45)),
 'heart':([.01,.01,.18,.8],dict(chin_width=-.61,chin_length=.03,nose_width=-.43,tip_up=.51,lip_width=.24,brow_up=.34),dict(lid_open=.42,lid_crease=.65,lip_seal=.68,lip_volume=.68,cheek_pad=.43,smile=.90,jaw_line=-.62,temple=.45)),
 'stone':([.94,.04,.01,.01],dict(chin_width=.56,chin_forward=.38,chin_length=.03,bridge=.13,tip_up=-.16,nose_width=.43,lip_width=.22,brow_up=-.28),dict(lid_open=-.05,lid_crease=-.29,lip_seal=.78,lip_volume=.21,cheek_pad=.34,smile=.01,jaw_line=.83,temple=.8)),
 'oval':([.09,.04,.39,.48],dict(chin_width=-.16,chin_length=.33,bridge=.24,nose_width=.56,lip_width=.41,lip_height=.43,brow_up=.24),dict(lid_open=.25,lid_crease=.35,lip_seal=.74,lip_volume=.88,cheek_pad=.74,smile=.43,jaw_line=.26)),
 'ember':([.3,.57,.05,.08],dict(chin_width=.32,chin_length=.16,nose_width=.61,nostrils=.54,lip_width=.52,lip_height=.49,bridge=.07,brow_up=.07),dict(lid_open=.19,lip_seal=.72,lip_volume=.95,smile=.49,jaw_line=.49,cheek_pad=.60)),
 'reed':([.33,.16,.41,.10],dict(chin_width=-.24,chin_length=.45,lip_width=-.1,bridge=.39,brow_up=.05,cheeks=.48),dict(lid_open=-.19,lip_seal=.75,lip_volume=.06,smile=.02,jaw_line=-.32,temple=-.47,cheek_pad=-.49)),
 'dawn':([.09,.12,.49,.30],dict(chin_width=-.07,chin_length=.06,lip_width=.24,bridge=-.14,tip_up=.24,nose_width=.23,brow_up=.38),dict(lid_open=.36,lip_seal=.88,lip_volume=.44,smile=.72,jaw_line=.10,temple=.15,cheek_pad=.72)),
 'flint':([.39,.58,.02,.01],dict(chin_width=.4,chin_length=.52,chin_forward=.45,bridge=.62,tip_up=-.33,nose_width=.31,lip_width=.34,brow_up=-.36),dict(lid_open=-.38,lid_crease=.48,lip_seal=.8,lip_volume=-.2,smile=.18,jaw_line=.64,temple=.12,cheek_pad=-.41))}
FIELDS='frame face style hair tone eyes outfit color glasses'.split()
ROWS={
 'atlas':'solid ridge crop silver rose slate utility pine round',
 'breeze':'compact arc pony black golden brown sailor ivory none',
 'cove':'tall oval wave espresso cocoa hazel collegiate lemon none',
 'forge':'broad stone buzz black golden brown utility rust none',
 'lilac':'slim heart wave copper porcelain jade knit iris round',
 'pulse':'solid ember buzz espresso umber brown collegiate ice none',
 'ink':'tall reed bob ash sienna jade sailor navy round',
 'sun':'classic dawn bun honey rose hazel utility sand none',
 'harbor':'compact flint crop chestnut sienna slate sailor teal none'}
LOOKS={k:dict(zip(FIELDS,v.split(),strict=True)) for k,v in ROWS.items()}
EXTRA={'face':['auto',*FACES],'tone':TONES,'eyes':EYES,'glasses':['none','round']}
HEIGHT={'classic':0,'broad':.149,'slim':.073,'compact':-.091,'solid':.048,'tall':.209}

def adjust(p,frame,gate):
    # Change each layer in the same rest space, keeping head and shoe shapes stable.
    x,y,z=p.T.copy()
    h=z+.6550345
    arm=gate((abs(x)-.19)/.12)
    waist=gate((.55-h)/.17)*gate((h+.22)/.22)
    hips=gate((.18-h)/.21)*gate((h+.64)/.5)
    limb=gate((.05-h)/.17)*gate((h+.69)/.2)*gate(abs(x)/.08)
    w,d,seat,shift,leg={'solid':(.155,.23,.049,.062,.17),'compact':(.063,.08,.09,.016,.08),
                        'tall':(-.078,-.061,-.036,.0,-.044)}[frame]
    p[:,0]+=x*(1-arm)*(w*waist+seat*hips)+arm*np.sign(x)*shift
    p[:,0]+=(x-np.sign(x)*.136)*leg*limb*(1-arm)
    p[:,1]+=(y-.086)*(d*waist+seat*hips+leg*limb)*(1-arm)
    p[:,2]-=HEIGHT[frame]*gate((.535-h)/1.18)
    return p

