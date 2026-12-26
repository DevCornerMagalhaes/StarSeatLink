COLORS = {'Foot':'#aaaaaa','Flight':'#0099ff','Combat':'#ff0000',
          'Mining':'#ff9900','Salvage':'#00ff55','Turret':'#bb33ff',
          'Crew':'#00ffdd','Scan':'#ffff00'}
RULES = {'On foot':'Foot','EVA':'Foot','Pilot':'Flight','Gunner':'Turret','Crew':'Crew'}
for role in ('Pilot','Crew','Gunner'):
    for op,mode in [('Mining','Mining'),('Salvage','Salvage'),('Turret','Turret'),
                    ('Scanning','Scan')]:
        RULES[role+' / '+op]=mode
RULES.update({'Pilot / Combat':'Combat','Pilot / Missile':'Combat'})
