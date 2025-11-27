################################################################################
# Script for pulling, printing, coding, and storing bill action information 
# using the congress.gov API
#
# Written October 2024 by Keegan Covey
################################################################################

import requests
import os
import csv
from colorama import Fore, Back, Style


################
#    GLOBAL    #
################

headers = {
    'accept': 'application/json',
}

params = {
	'offset': '0',
	'limit': '250',
    'api_key': '', # place your API key here
}

s = ('introduced', 
	'in committee',
	'out of committee, to floor',
	'straight to floor',
	'passed 1st house', 
	'ready to sign',
	'signed into law', 
	'dead')

key_actions = []	# 
all_actions = []	# 

file_name = "bill_actions.csv"



#######################
#    FUNCTION DECS    #
#######################

###### do API call to get list of bill actions in json form, then convert to dic
def get_actions(url):
	
	try:
		response = requests.get(url, params=params, headers=headers)
		
		if response.status_code == 200:
			actions = response.json()
			return actions
		else:
			print("API error code", response.status_code)
			return None
	except requests.exceptions.RequestException as e:
		print("NETWORK ERROR:", e)
		return None


###### get user input for which bill to look up, return combined string
def get_bill():
	get_input = input("Bill type?\n\n"+
				"0: Quit\n" +
				"1: House (H.R.)\n"+
				"2: Senate (S.)\n"+
				"3: House Resolution (H.Res.)\n"+
				"4: Senate Resolution (S.Res.)\n"+
				"5: House Joint Resolution (H.J.Res.)\n"+
				"6: Senate Joint Resolution (S.J.Res.)\n>")
				
	try:
		option = int(get_input)
	except Exception as e:
		print("ERROR:",e)
		return None

	match option:
		case 0: return None
		case 1: bill_type = "hr"
		case 2: bill_type = "s"
		case 3: bill_type = "hres"
		case 4: bill_type = "sres"
		case 5: bill_type = "hjres"
		case 6: bill_type = "sjres"
		case _:
			print("ERROR: Invalid input")
			return None

	try:
		bill_num = int(input("Bill number?\n>"))
	except Exception as e:
		print("ERROR:",e)
		return None
	
	return f"{bill_type}/{bill_num}"
	
	
###### output actions so far and return bill status
def print_actions(actions):
	status = s[0]
	last_status = status
	last_type = ''
	for a in reversed(actions['actions']):
		atype = a['type']
		atext = a['text']
		s_change = 0
		t_change = 0
		
		action = f"{a['actionDate']}\t{a['type']}\t{a['text']}"
		
		if a['type'] != last_type:
			last_type = a['type']
			t_change = 1
		
		# bill failed and is dead
		if "failed of passage/not agreed to in" in action.lower():
			print(Fore.RED, action)
			status = s[7]
			
		# bill passed a vote
		elif "passed/agreed to in" in action.lower():
			if status == s[4]: 
				status = s[5]
				print(Fore.GREEN, "***",action)
			elif status == s[0]:					# to vote, no committee
				status = s[3]
				print(Fore.MAGENTA, "***",action)
			else: 
				status = s[4]
				print(Fore.BLUE, action)
		
		# to committee
		if status == s[0] and (atype == 'Committee' or (atype == 'IntroReferral' and "committee" in atext.lower())):
			status = s[1]
			print(Fore.CYAN, Style.DIM, action)
				
		# to floor 
		elif atype == 'Floor':
			if status == s[1]:	
				status = s[2]
				print(Fore.CYAN, action)
			elif status == s[0]:
				status = s[3]
				print(Fore.MAGENTA, action)
			else:
				print(Style.RESET_ALL, action)
				
		elif atype == 'BecameLaw':
			print(Fore.YELLOW, action)
			status = s[6]
			
		else:
			print(Style.RESET_ALL, action)
		
		if status != last_status:
			s_change = 1
			last_status = status
		
		if 'actionCode' not in a.keys():
			a['actionCode'] = '***'
		
		new_row = [a['actionCode'], bill_label, a['type'], a['text'], status, s_change, t_change]
		if new_row not in all_actions:
			key_actions.append(new_row)
			all_actions.append(new_row)
		
	return status


###### Write list of saved actions to a CSV file
def write_to_csv(key_actions):
	if os.path.exists(file_name):						
		print(file_name, "exists; appending rows")
		file = open(file_name, 'a+', newline = '')
		
		csv_read = csv.reader(file)
		for row in csv_read:
			all_actions.append(row)
		
		with file:
			writer = csv.writer(file)
			for a in key_actions:
				writer.writerow(a)
	else:								# File does not exist, start from scratch
		print("Creating", file_name)
		file = open(file_name, 'w', newline = '')
		with file:
			header = ['act_code', 'bill_label', 'action_type', 'action_text', 'status', 'status_changed', 'type_changed']
			writer = csv.writer(file)
			writer.writerow(header)
			for a in key_actions:
				writer.writerow(a)



####################
#    START MAIN    #
####################

# input loop keeps asking for new bills forever
while True:

	bill_label = get_bill()
	
	if bill_label is None:
		break
	
	url = f"https://api.congress.gov/v3/bill/118/{bill_label}/actions"
	actions = get_actions(url)

	if actions:
		status = print_actions(actions)
		print(Style.RESET_ALL, "\n\n*** CURRENT BILL STATUS:",status,"*** \n")
	else:
		print("Oopsie doopsie, no action on that bill yet!")
	
	#get_input = input("Write to CSV? y/n\n>")
	#if get_input.lower() == "y":
	if not key_actions:
		print("Bill already in CSV!\n")
	else:
		print("Writing actions to CSV...\n")
		write_to_csv(key_actions)
	
	key_actions.clear()
		