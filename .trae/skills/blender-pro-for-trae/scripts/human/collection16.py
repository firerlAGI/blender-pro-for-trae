# SPDX-License-Identifier: GPL-3.0-or-later
"""Additional adult identities and wardrobe for 0.16, 2026-12-31."""
from collection15 import (FRAMES,HAIR,TONES,EYES,COLORS,HEIGHT,adjust,
                          FACES as PREVIOUS, LOOKS as OLD, EXTRA as OPTIONS,
                          STYLES as HAIRSTYLES, OUTFITS as TOPS)

STYLES=(*HAIRSTYLES,'coils','braids','crest')
OUTFITS=(*TOPS,'tee','polo','hoodie','puffer')
PANTS=('fitted','straight','shorts')
# Separate blends, not aliases of existing faces.
FACES={**PREVIOUS,
 'fern':([.035,.025,.64,.30],dict(chin_width=-.35,chin_length=.13,bridge=.17,cheeks=.17,nose_width=.02,lip_width=.25,brow_up=.17),dict(lid_open=.31,lid_crease=.49,lip_seal=.86,cheek_pad=.68,smile=.78,lip_volume=.42,jaw_line=-.26)),
 'jet':([.5,.35,.08,.07],dict(chin_width=.53,chin_length=.25,bridge=.44,nose_width=.33,brow_up=-.27,lip_height=.19,lip_width=.22),dict(lid_open=-.35,lid_crease=.23,lip_seal=.62,smile=.21,lip_volume=.36,jaw_line=.81,cheek_pad=.12)),
 'clay':([.13,.06,.32,.49],dict(chin_width=.08,bridge=.04,nose_width=.61,nostrils=.41,lip_width=.45,lip_height=.4,cheeks=.57,brow_up=.36),dict(lip_seal=.71,lid_open=.17,lid_crease=.4,smile=.55,lip_volume=.89,jaw_line=.25,temple=.65,cheek_pad=.66)),
 'alder':([.19,.72,.04,.05],dict(chin_width=.36,chin_forward=.26,chin_length=.27,bridge=.61,nose_width=.07,tip_up=-.29,lip_height=-.09,brow_up=-.16),dict(lip_seal=.51,lid_open=-.17,lid_crease=.3,smile=.05,lip_volume=-.21,jaw_line=.7,temple=.16,cheek_pad=-.38)),
 'luna':([.06,.03,.2,.71],dict(chin_width=-.37,chin_length=.10,bridge=.44,tip_up=.18,nose_width=-.26,brow_up=.40,lip_width=.06),dict(lid_open=.43,lid_crease=.74,lip_seal=.69,lip_volume=.52,smile=.39,jaw_line=-.3,cheek_pad=.22)),
 'bay':([.16,.68,.09,.07],dict(chin_width=.15,chin_forward=.35,nose_width=.57,nostrils=.53,bridge=.09,lip_width=.53,lip_height=.55,brow_up=.14),dict(lip_seal=.62,lid_open=.09,lid_crease=.16,smile=.53,lip_volume=.87,jaw_line=.3,cheek_pad=.44)),
 'jade':([.15,.02,.81,.02],dict(chin_width=-.12,chin_length=.30,bridge=.1,lip_width=.19,cheeks=.25,brow_up=.16),dict(lip_seal=.92,lid_open=-.14,lid_crease=-.2,cheek_pad=.28,smile=.14,lip_volume=.21,jaw_line=.15)),
 'ash':([.75,.20,.03,.02],dict(chin_width=.32,chin_length=.24,bridge=.24,chin_forward=.31,tip_up=.09,lip_width=.16,brow_up=-.23,cheeks=.45),dict(lip_seal=.89,lid_open=-.1,smile=.26,lip_volume=.09,jaw_line=.38,temple=.42))}
EXTRA={**OPTIONS,'face':['auto',*FACES],'pants':PANTS,'skin':['natural','freckles','classic']}
ROWS={
 'maple':'classic fern braids chestnut golden hazel hoodie pine none straight freckles',
 'jet':'broad jet crest black sienna brown puffer rust none straight natural',
 'sol':'tall clay coils espresso cocoa brown tee lemon none shorts natural',
 'alpine':'solid alder crop silver rose slate puffer navy round straight natural',
 'pearl':'slim luna braids honey porcelain jade polo wine none fitted freckles',
 'court':'broad bay coils black umber brown polo ivory none shorts natural',
 'mist':'compact jade bob black golden brown hoodie iris round straight natural',
 'dune':'tall ash crest ash golden hazel tee sage none fitted freckles'}
LOOKS={**OLD,**{name:dict(zip('frame face style hair tone eyes outfit color glasses pants skin'.split(),row.split(),strict=True))
                  for name,row in ROWS.items()}}

