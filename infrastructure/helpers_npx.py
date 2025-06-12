import time
import requests
import json


def log(session, port, event_code, event_status, additional=True, p=True):

    session_time = time.time()

    if port is None:
        log_string = f'{session_time},nan,nan,nan,nan,nan,nan,{event_code},{event_status}'

    else:
        if additional:
            if session.available_time is not None:
                available_time = time.time() - session.available_time
            else:
                available_time = None
            if session.occupied_time is not None:
                occupied_time = time.time() - session.occupied_time
            else:
                occupied_time = None
            log_string = f'{session_time},{session.n_trial},{available_time},{session.n_occupancy},{occupied_time},{port.type},{port.available},{event_code},{event_status}'
        else:
            log_string = f'{session_time},nan,nan,nan,nan,{port.type},{port.availability},{event_code},{event_status}'
        
        if additional and p:
            print_avail = 'O' if port.available else 'X'
            print_event = {0: 'Session',
                         1: 'Block',
                         2: 'Trial',  # event_status here is the 4 variable returned from session.set_next_trial()
                         3: 'Buzzer',
                         4: 'LED',  # skips printing; 1/-1 own port, 2/-2 center port cue
                         5: 'Head',
                         6: 'Lick',  # skips printing
                         7: 'Rew Avail',
                         8: 'Rew Deliv',  # event_status here is port.volume
                         9: 'Rew Cnsmp',  # event_status = None
                         10: 'Camera',  # this is the pi's camera
                         11: 'Port',
                         12: 'Occp',
                         100: 'Cam Trigger'  # sends a trigger to Basler, 1 is pull-up and -1 is pull-down
                         }
            print(f'{time.strftime("%H:%M:%S")}   Trial {session.n_trial}   Port {port.type} {print_avail}   {print_event[event_code]} {event_status}')
        elif p:
            print(f'{time.strftime("%H:%M:%S")}   Trial {session.n_trial}   Port {port.type} {print_avail}   {print_event[event_code]} {event_status}')
    
    session.f_event.write(log_string + '\n')  # should turn off cam trigger write-to-file after debugging!


def send_slack_message(message):
    webhook_url = "https://hooks.slack.com/triggers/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"
    payload = {"channel": "U03HQH63PM0",
               "text": message}
    response = requests.post(webhook_url, data=json.dumps(payload),
                             headers={'Content-Type': 'application/json'})
    if response.status_code != 200:
        raise ValueError("Request to slack returned an error %s, the response is:\n%s"
                         % (response.status_code, response.text))


def run(session):
    ''' wrapped in Session.run_session() '''
    while session.ongoing:  # Only difference between common and rehab versions
        for port in session.ports:
            port.housekeeping()
        for port in session.ports:
            port.portchecks()
        session.check_basler()
        session.check_timeout()
