from step_definitions import *

go_to_find_owners()
find_owners_by_last_name("Franklin")
start_booking_visit("Leo")
# The application only takes visits after today, by the real clock: a date far ahead
# keeps this test passing for years
enter_visit_details("2099-06-01", "rabies shot")
checkpoint("visit_form")
submit_visit()
