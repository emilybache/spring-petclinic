from step_definitions import *

# No first name, and a telephone number that's too short
go_to_find_owners()
start_adding_owner()
enter_owner_details("", "Lovelace", "12 Analytical Street", "London", "012-345")
submit_owner()
# The form comes back with errors. Its printout doesn't show what's in the fields, so:
print_form_state()
