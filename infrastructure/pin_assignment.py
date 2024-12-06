pinGlobal = {
    'sound': 21
}

pinCenter = {
    'LEDs': [14, 4],
    'head': 26,
    'lick': 20,
    'reward': None
}

pinLeft = {  # now Offer
    'LEDs': [22, 27],
    'cue': 14,
    'head': 18,
    'lick': 17,
    'reward': 12  # p3
}

pinRight = {  # now Wait
    'LEDs': [9, 25],
    'cue': 4,
    'head': 10,
    'lick': 24,
    'reward': 5,  # p3
    'reward_blocked': [13, 6, 5]  # blocks -> order follows volume
}
