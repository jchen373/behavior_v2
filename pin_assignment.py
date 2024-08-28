pinGlobal = {
    'sound': 25
}

pinCenter = {
    # 'leftLED': 23,
    # 'rightLED': 24,
    'LEDs': None,
    'head': 22,
    'lick': 27,
    'reward': None
}

pinLeft = {  # now Offer
    # 'leftLED': 6,
    # 'rightLED': 13,
    'LEDs': [6, 13, 23],
    'head': 12,
    'lick': 16,
    'reward': 4
}

pinRight = {  # now Wait
    # 'leftLED': 20,
    # 'rightLED': 21,
    'LEDs': [20, 21, 24],
    'head': 19,
    'lick': 26,
    'reward': 9,
    'reward_blocked': [10, 9, 11]  # blocks -> order follows volume
}
