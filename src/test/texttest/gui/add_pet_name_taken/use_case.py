from step_definitions import *

# George Franklin already has a pet called Leo
go_to_find_owners()
find_owners_by_last_name("Franklin")
start_adding_pet()
enter_pet_details("Leo", "2020-05-17", "dog")
submit_pet()
# The form comes back with an error. Its printout doesn't show what's in the fields, so:
print_form_state()
