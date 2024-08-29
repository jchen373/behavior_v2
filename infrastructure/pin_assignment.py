pinGlobal = {
    'sound': 24
}

pinCenter = {
    # 'leftLED': 15,
    # 'rightLED': 18,
    'LEDs': None,
    'head': 22,
    'lick': 27,
    'reward': None
}

pinLeft = {  # now Offer
    # 'leftLED': 6,
    # 'rightLED': 13,
    'LEDs': [6, 13, 15],
    'head': 12,
    'lick': 16,
    'reward': 4  # default p2 volume
}

pinRight = {  # now Wait
    # 'leftLED': 20,
    # 'rightLED': 21,
    'LEDs': [18, 20, 21],
    'head': 19,
    'lick': 26,
    'reward': 9,  # default p2 volume
    'reward_blocked': [8, 9, 10]  # blocks -> order follows volume
}
