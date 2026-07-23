# Test Ren'Py Script
image eileen happy = "sprites/eileen.png"

label start:
    scene scene_01
    show eileen happy
    
    play music "audio/music.ogg"
    
    $ dynamic_img = "gui/button_%s.png" % button_type
    show expression dynamic_img
    
    return
