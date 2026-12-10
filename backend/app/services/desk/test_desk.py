# Request to move manually desk from 1000 to 900
# Request to move manually desk from 1000 to 900, but desk moves 


# State:
# - Physical desk height (updated every 5s, notified)
# - Pending user action (hidden, notified)
#    - Like user clicking to change a profile -> desired_profile, desired_desk_height
#    - User using physical buttons -> physical desk height changes, but also intention (cancel, but not sure if it's detectable)
#      - If not detectable, either desired height gets ignored by API and we get no updates = will not update, or user physical inputs do nothing.
#      - Can try reading "expected" velocity, but it is problematic, and collisions or heavy objects on top might cause issues
#    - User using the slider to change desired height -> desk_profile = null, desired_desk_height
# - Desired desk height (always clear, notified)
# Actions:
# - Set new profile
# - Automatic profile changing sets new desired profile

# Variable: desired_desk_height_mm
# Variable: is_height_autocorrection_enabled (is cleared desired desk height same)


