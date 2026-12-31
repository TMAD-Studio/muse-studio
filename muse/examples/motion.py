# a twin-tailed fighter: quick and proud
spring("bust", speed=2.6); swing("tail", weight=.6); swing("hair", weight=.4); swing("cape", weight=.4, settle=1.6)
idle(1.2)
walk(steps=5, stride=3.5, pace=2.0, sway=1.1)
idle(.8)
jump(height=1.8)
idle(1.6)                                          # time for everything to settle; meanwhile hand on the hip
keys("arm_out.L", [(0,0),(.5,42),(1.5,42),(2.1,0)])
keys("elbow.L", [(0,0),(.5,75),(1.5,75),(2.1,0)])
turn(-360, pace=2.6)
wave("right", times=2)
idle(1.8)
camera([(0,-40),(5,-20),(9,-20),(15,20)])
