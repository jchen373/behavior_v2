'''
Last updated: 8-19-2024
All the auxiliary methods that do not belong to a specific class.
'''

import time


def log(session, port, key, status, additional=True, p=True):
    '''
    key/status lookup table:
    [0-2 universal, 3-8, 10-11 port-specific]
    0 (1) session start (-1) end
    1 (1) block start (-1) end
    2 (1) buzzer on (-1) off
    3 (1) LED on (-1) off
    4 (1) head occupied (-1) unoccupied
    5 (1) lick occupied (-1) unoccupied
    6 (1) reward available (-1) unavailable
    7 reward delivered
    8 reward harvested
    9 camera frame taken
    10 (1) port availability on (-1) off
    11 (1) port occupancy on (-1) off
    12 drawing new offer time
    '''
    session_time = time.time()
    if port is None:
        log_string = f'{session_time},nan,nan,nan,nan,nan,nan,{key},{status}'
    else:
        if additional:
            available_time = time.time() - session.available_time
            occupied_time = time.time() - session.occupied_time
            log_string = f'{session_time},{session.n_wait_avail},{available_time},{session.n_occupancy},{occupied_time},{port.name},{port.available},{key},{status}'
        else:
            log_string = f'{session_time},nan,nan,nan,nan,{port.name},{port.availability},{key},{status}'
        if additional and p:
            printed_a = 'O' if port.available else 'X'
            printed_b = {0: 'Session',
                         1: 'Block',
                         2: 'Buzzer',
                         3: 'LED',
                         4: 'Head',
                         5: 'Lick',
                         6: 'Reward',  # Available
                         7: 'Delivery',
                         8: 'Consumption',
                         9: 'Camera',
                         10: 'Port',  # Available
                         11: 'Occupancy',
                         12: 'Offer Time'}
            print(f'{time.strftime("%H:%M:%S")}   Trial {session.n_wait_avail}   Port {port.name} {printed_a}   {printed_b[key]} {status}')
        elif p:
            print(log_string)
    session.f.write(log_string + '\n')

def get_optimal_boundary(wait_volume, offer_volume, wait_time, wait_consumption=1, wait_travel=0.5, offer_consumption=1, offer_travel=0.5):
    optimal_boundary = ((wait_time + wait_consumption + wait_travel) * offer_volume - (offer_consumption + offer_travel) * wait_volume) / wait_volume
    return optimal_boundary

def run(session, session_start_time, total_session_time, ports):
    ''' wrapped in Session.run_session() '''
    while time.time() < session_start_time + total_session_time * 60:
        for port in ports:
            port.housekeeping()
        for port in ports:
            port.portchecks()
