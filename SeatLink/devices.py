"""Published VKB lamp maps. Lamp id, name and color kind come from the MobiFlight definitions."""

# kind: br blue/red, rgb, gr green/red, mono
DEVICES = {
    '012B': {'stick': ('STECS Mini', [(0, 'On', 'br'), (1, 'Frame', 'rgb'), (2, 'DNT', 'rgb'), (3, 'Lock', 'rgb')])},
    '012C': {'stick': ('STECS Mini Plus', [(0, 'On', 'br'), (1, 'Frame', 'rgb'), (2, 'DNT', 'rgb'), (3, 'Lock', 'rgb')])},
    '012D': {'stick': ('STECS Standard', [(0, 'On', 'br'), (1, 'Frame', 'rgb'), (2, 'DNT', 'rgb'), (3, 'Lock', 'rgb'), (10, 'STEM On', 'br')])},
    '012E': {
        'stick': ('STECS Max', [(0, 'On', 'br'), (1, 'Frame', 'rgb'), (2, 'DNT', 'rgb'), (3, 'Lock', 'rgb'), (10, 'STEM On', 'br')]),
        'fsm': ('STECS Max with FSM.GA', [(0, 'On', 'br'), (1, 'Frame', 'rgb'), (2, 'DNT', 'rgb'), (3, 'Lock', 'rgb'), (10, 'STEM On', 'br'),
                                         (11, 'FSM HDG', 'gr'), (12, 'FSM TRK', 'gr'), (13, 'FSM NAV', 'gr'), (14, 'FSM APR', 'gr'),
                                         (15, 'FSM ALT', 'gr'), (16, 'FSM LVL', 'gr'), (17, 'FSM VNAV', 'gr'), (18, 'FSM IAS', 'gr'),
                                         (19, 'FSM AP', 'gr'), (20, 'FSM FD', 'gr'), (21, 'FSM YD', 'gr'), (22, 'FSM VS', 'gr')]),
    },
    '0200': {'stick': ('Gladiator R', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono')])},
    '0201': {'stick': ('Gladiator L', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono')])},
    '0204': {'stick': ('Gladiator R SEM', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono'),
                                          (12, 'SEM A1', 'gr'), (13, 'SEM A2', 'gr'), (14, 'SEM B1', 'gr'), (15, 'SEM B2', 'gr'),
                                          (16, 'SEM B3', 'gr'), (17, 'Gear left', 'gr'), (18, 'Gear center', 'gr'), (19, 'Gear right', 'gr')])},
    '0205': {'stick': ('Gladiator L SEM', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono'),
                                          (12, 'SEM A1', 'gr'), (13, 'SEM A2', 'gr'), (14, 'SEM B1', 'gr'), (15, 'SEM B2', 'gr'),
                                          (16, 'SEM B3', 'gr'), (17, 'Gear left', 'gr'), (18, 'Gear center', 'gr'), (19, 'Gear right', 'gr')])},
    '0210': {'stick': ('Gladiator R THQ', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono')])},
    '0214': {'stick': ('Gladiator R SEM THQ', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono'),
                                              (12, 'SEM A1', 'gr'), (13, 'SEM A2', 'gr'), (14, 'SEM B1', 'gr'), (15, 'SEM B2', 'gr'),
                                              (16, 'SEM B3', 'gr'), (17, 'Gear left', 'gr'), (18, 'Gear center', 'gr'), (19, 'Gear right', 'gr')])},
    '0220': {
        'stick': ('Gladiator R', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono')]),
        'fsm': ('Gladiator R with FSM.GA', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono'),
                                           (12, 'FSM HDG', 'gr'), (13, 'FSM TRK', 'gr'), (14, 'FSM NAV', 'gr'), (15, 'FSM APR', 'gr'),
                                           (16, 'FSM ALT', 'gr'), (17, 'FSM LVL', 'gr'), (18, 'FSM VNAV', 'gr'), (19, 'FSM IAS', 'gr'),
                                           (20, 'FSM AP', 'gr'), (21, 'FSM FD', 'gr'), (22, 'FSM YD', 'gr'), (23, 'FSM VS', 'gr')]),
    },
    '0224': {
        'stick': ('Gladiator R SEM', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono'),
                                     (12, 'SEM A1', 'gr'), (13, 'SEM A2', 'gr'), (14, 'SEM B1', 'gr'), (15, 'SEM B2', 'gr'),
                                     (16, 'SEM B3', 'gr'), (17, 'Gear left', 'gr'), (18, 'Gear center', 'gr'), (19, 'Gear right', 'gr')]),
        'fsm': ('Gladiator R SEM with FSM.GA', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono'),
                                               (12, 'SEM A1', 'gr'), (13, 'SEM A2', 'gr'), (14, 'SEM B1', 'gr'), (15, 'SEM B2', 'gr'),
                                               (16, 'SEM B3', 'gr'), (17, 'Gear left', 'gr'), (18, 'Gear center', 'gr'), (19, 'Gear right', 'gr'),
                                               (20, 'FSM HDG', 'gr'), (21, 'FSM TRK', 'gr'), (22, 'FSM NAV', 'gr'), (23, 'FSM APR', 'gr'),
                                               (24, 'FSM ALT', 'gr'), (25, 'FSM LVL', 'gr'), (26, 'FSM VNAV', 'gr'), (27, 'FSM IAS', 'gr'),
                                               (28, 'FSM AP', 'gr'), (29, 'FSM FD', 'gr'), (30, 'FSM YD', 'gr'), (31, 'FSM VS', 'gr')]),
    },
    '0600': {'stick': ('Gladiator KG12', [(0, 'Sys', 'br')])},
    '0A00': {'stick': ('Gladiator F14', [(0, 'Sys', 'br')])},
    '2204': {'stick': ('GNX SEM', [(0, 'Sys', 'br'), (10, 'SEM A1', 'gr'), (11, 'SEM A2', 'gr'), (12, 'SEM B1', 'gr'),
                                  (13, 'SEM B2', 'gr'), (14, 'SEM B3', 'gr'), (15, 'Gear left', 'gr'), (16, 'Gear center', 'gr'), (17, 'Gear right', 'gr')])},
    '2210': {'stick': ('GNX THQ', [(0, 'Sys', 'br')])},
    '2214': {'stick': ('GNX SEM THQ', [(0, 'Sys', 'br'), (10, 'SEM A1', 'gr'), (11, 'SEM A2', 'gr'), (12, 'SEM B1', 'gr'),
                                      (13, 'SEM B2', 'gr'), (14, 'SEM B3', 'gr'), (15, 'Gear left', 'gr'), (16, 'Gear center', 'gr'), (17, 'Gear right', 'gr')])},
    '2220': {'stick': ('GNX FSM.GA', [(0, 'Sys', 'br'), (10, 'FSM HDG', 'gr'), (11, 'FSM TRK', 'gr'), (12, 'FSM NAV', 'gr'),
                                     (13, 'FSM APR', 'gr'), (14, 'FSM ALT', 'gr'), (15, 'FSM LVL', 'gr'), (16, 'FSM VNAV', 'gr'),
                                     (17, 'FSM IAS', 'gr'), (18, 'FSM AP', 'gr'), (19, 'FSM FD', 'gr'), (20, 'FSM YD', 'gr'), (21, 'FSM VS', 'gr')])},
    '2224': {
        'stick': ('GNX SEM', [(0, 'Sys', 'br'), (10, 'SEM A1', 'gr'), (11, 'SEM A2', 'gr'), (12, 'SEM B1', 'gr'),
                              (13, 'SEM B2', 'gr'), (14, 'SEM B3', 'gr'), (15, 'Gear left', 'gr'), (16, 'Gear center', 'gr'), (17, 'Gear right', 'gr')]),
        'fsm': ('GNX SEM with FSM.GA', [(0, 'Sys', 'br'), (10, 'SEM A1', 'gr'), (11, 'SEM A2', 'gr'), (12, 'SEM B1', 'gr'),
                                       (13, 'SEM B2', 'gr'), (14, 'SEM B3', 'gr'), (15, 'Gear left', 'gr'), (16, 'Gear center', 'gr'), (17, 'Gear right', 'gr'),
                                       (18, 'FSM HDG', 'gr'), (19, 'FSM TRK', 'gr'), (20, 'FSM NAV', 'gr'), (21, 'FSM APR', 'gr'),
                                       (22, 'FSM ALT', 'gr'), (23, 'FSM LVL', 'gr'), (24, 'FSM VNAV', 'gr'), (25, 'FSM IAS', 'gr'),
                                       (26, 'FSM AP', 'gr'), (27, 'FSM FD', 'gr'), (28, 'FSM YD', 'gr'), (29, 'FSM VS', 'gr')]),
    },
    '2230': {'stick': ('GNX THQ FSM.GA', [(0, 'Sys', 'br'), (10, 'FSM HDG', 'gr'), (11, 'FSM TRK', 'gr'), (12, 'FSM NAV', 'gr'),
                                         (13, 'FSM APR', 'gr'), (14, 'FSM ALT', 'gr'), (15, 'FSM LVL', 'gr'), (16, 'FSM VNAV', 'gr'),
                                         (17, 'FSM IAS', 'gr'), (18, 'FSM AP', 'gr'), (19, 'FSM FD', 'gr'), (20, 'FSM YD', 'gr'), (21, 'FSM VS', 'gr')])},
    '2234': {'stick': ('GNX SEM THQ', [(0, 'Sys', 'br'), (10, 'SEM A1', 'gr'), (11, 'SEM A2', 'gr'), (12, 'SEM B1', 'gr'),
                                      (13, 'SEM B2', 'gr'), (14, 'SEM B3', 'gr'), (15, 'Gear left', 'gr'), (16, 'Gear center', 'gr'), (17, 'Gear right', 'gr')])},
    '3200': {'stick': ('Gladiator OT R', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono')])},
    '3201': {'stick': ('Gladiator OT L', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono')])},
    '3204': {'stick': ('Gladiator OT R SEM', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono'),
                                             (12, 'SEM A1', 'gr'), (13, 'SEM A2', 'gr'), (14, 'SEM B1', 'gr'), (15, 'SEM B2', 'gr'),
                                             (16, 'SEM B3', 'gr'), (17, 'Gear left', 'gr'), (18, 'Gear center', 'gr'), (19, 'Gear right', 'gr')])},
    '3205': {'stick': ('Gladiator OT L SEM', [(0, 'Sys', 'br'), (10, 'Grip oval', 'rgb'), (11, 'Grip dot', 'mono'),
                                             (12, 'SEM A1', 'gr'), (13, 'SEM A2', 'gr'), (14, 'SEM B1', 'gr'), (15, 'SEM B2', 'gr'),
                                             (16, 'SEM B3', 'gr'), (17, 'Gear left', 'gr'), (18, 'Gear center', 'gr'), (19, 'Gear right', 'gr')])},
}

# Gladiator bases expose the left red and right blue lamps as one address.
SPLIT = {pid for pid in DEVICES if pid[:2] in ('02', '06', '0A', '32')}
LEFT, RIGHT = -1, -2


def known(pid):
    return pid in DEVICES


def paired(pid):
    return pid in SPLIT


def profiles(pid):
    return tuple(DEVICES[pid]) if known(pid) else ()


def default_profile(pid):
    return min(profiles(pid), key=lambda key: (len(DEVICES[pid][key][1]), key))


def profile_name(pid, key):
    return DEVICES[pid][key][0]


def raw(pid, key):
    return DEVICES[pid][key][1]


def shown(pid, key=None):
    key = key or default_profile(pid)
    ids = [lamp for lamp, _, _ in raw(pid, key)]
    if paired(pid):
        return (LEFT, RIGHT, *[lamp for lamp in ids if lamp])
    return tuple(ids)


def kind(pid, lamp):
    if lamp in (LEFT, RIGHT):
        return 'split'
    for key in profiles(pid):
        for found, _, color in raw(pid, key):
            if found == lamp:
                return color
    raise KeyError(lamp)


def label(pid, lamp, key=None):
    if lamp == LEFT:
        return 'Base left · red'
    if lamp == RIGHT:
        return 'Base right · blue'
    key = key or default_profile(pid)
    for found, name, _ in raw(pid, key):
        if found == lamp:
            return name
    for other in profiles(pid):
        for found, name, _ in raw(pid, other):
            if found == lamp:
                return name
    return f'Lamp {lamp}'


def gear(pid, key=None):
    key = key or default_profile(pid)
    return tuple(lamp for lamp, name, _ in raw(pid, key) if name.startswith('Gear'))


def carries(pid, lamp):
    return any(lamp in shown(pid, key) or lamp == 0 for key in profiles(pid))
