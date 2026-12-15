from step_definitions import *

go_to_find_owners()
find_owners_by_last_name("Franklin")  # the only one: goes straight to his page
start_adding_pet()
enter_pet_details("Fluffy", "2020-05-17", "hamster")
submit_pet()
