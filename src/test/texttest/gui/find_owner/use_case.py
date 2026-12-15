from step_definitions import *

go_to_find_owners()
find_owners_by_last_name("Davis")
checkpoint("owners_found")
open_owner("Betty Davis")
