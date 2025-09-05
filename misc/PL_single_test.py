#for use with NI USB-6212 DAQ with Optics in Motion Fast Steering Mirror and Newport CC-Conex Stage
#Useful to testing drift
#MK 2024

#Imports
from base.local_spinapi import ns,us,ms
from time import localtime, strftime
from base.connectionConfig import *
import base.PBcontrol as PBctl
import numpy as np
import sys
# from reader_TimeTagger_PLscan import Reader_TimeTagger_PL
# import nidaqmx
import TimeTagger
import time
from scipy.optimize import curve_fit
import base.NewPort_Conex as CC
# import DAQcontrol as DAQctl
# from reader_daq import Reader_DAQ
import matplotlib.pyplot as plt

#definitions
ns = 1.
us = 1000.
ms = 1000000.
t_min = 1e3/PBclk #in ns
sequence = 'PLscanSeq'  #still read in data the same way...

####USER_INPUT####
#--------------------------#

#Save info
saveFileName = "PL_depth_"
savePath = "M:\Michele Kelley\Data"
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName + dateTimeStr

#Choose the reader
# reader = Reader_TimeTagger_PL() #for SPCM
# reader = Reader_DAQ() #for DAQ

#Experiment parameters
t_duration = t_min*round(1*ms/t_min) #time laser is on during each average
Nsamples = 10 #number of averages in epoch
Nepochs = 5000 #idk
# Ndrift = 25 #how many epchs to collect before fixing drift...
correctDriftTime = 100 #in mins -- how often we want to correct drift...

#Initial position
xint = 0  #set initial x position, should be taken from previous scan
yint = 0  #set initial y position, should be taken from previous scan
zint = 0  #set initial z position (if need be)

#Drift correction - set distance left and right (ie. voltage) to sweep left and right of current position for drift
deltaX = 2 #ie 2 left and 2 right...
deltaY = 2
deltaZ = 2 #idk 

#steps for drift correction
xSteps = 10 #limited by DAQ ---16 bit resolution on DAQ (65,536 values) note FSM can make steps small as 2 urad with +/-1.5 degrees, suggests 750,000 steps 
ySteps = 10 #^^^  
zSteps = 10 
#---------------------------------#

dataPL = np.zeros((xSteps, ySteps)) #cts/s
dataFSM_x = np.zeros((xSteps, ySteps)) #where the mirror actually is in x
dataFSM_y = np.zeros((xSteps, ySteps)) #where the mirror actually is in y

PBchannels = {'AOM':AOM,'DAQ':DAQ,'STARTtrig':STARTtrig}
timeperepoch = t_min*round((t_duration+300*ns)/t_min)*Nsamples*1000 #in ps

#Prep reader
TimeTagger.setTimeTaggerChannelNumberScheme(2)
tagger = TimeTagger.createTimeTagger()
sync = TimeTagger.SynchronizedMeasurements(tagger)

countrate = TimeTagger.Countrate(sync.getTagger(),
                                 channels=[1])


#setup stage
stage = CC.ConexCC(com_port='com3', velocity=0.1)
stage.go_to_zero()

pos = stage.return_cur_pos()
print(round(pos/1000,3))

ready = stage.wait_for_ready(timeout=5)


#Program pulseblaster..
sequenceArgs = [t_duration]
PBctl.programPB(sequence=sequence,sequenceArgs=sequenceArgs)

# #Prep DAQ AO
# with nidaqmx.Task() as task_x_AO:
#     task_x_AO.ao_channels.add_ao_voltage_chan("Dev1/ao0") #AO0 for x
# with nidaqmx.Task() as task_y_AO:
#     task_y_AO.ao_channels.add_ao_voltage_chan("Dev1/ao1") #AO1 for y
#
# #Prep DAQ AI
# with nidaqmx.Task() as task_x_AI:
#     task_x_AI.ai_channels.add_ai_voltage_chan("Dev1/ai0") #AI0 for x
# with nidaqmx.Task() as task_y_AI:
#     task_y_AI.ai_channels.add_ai_voltage_chan("Dev1/ai1") #AI1 for y


def scanX(x_current, deltaX, xSteps): #scan x FSM; returns x vs PL
    x_scan = np.linspace(x_current-deltaX, x_current+deltaX, xSteps)
    xdata = np.zeros(len(x_scan), 2)
    i=0
    for x in x_scan:
        task_x_AO.write(x) #set x position
        time.sleep(0.005) #let FSM settle

        #okay read out PL
        data = reader.read(timeperepoch)
        PL = (data[0]/data[1]/t_duration) #mean of counts per nanosecond

        #package data
        xdata[i] = np.array([x, PL])
        i += 1

    return xdata

def scanY(y_current, deltaY, ySteps): #scan x FSM; return y vs PL

    y_scan = np.linspace(y_current-deltaY, y_current+deltaY, ySteps)
    ydata = np.zeros(len(y_scan), 2)
    i=0
    for y in y_scan:
        task_y_AO.write(y) #set x position
        time.sleep(0.005) #let FSM settle

        #okay read out PL
        data = reader.read(timeperepoch)
        PL = (data[0]/data[1]/t_duration) #mean of counts per nanosecond

        #package data
        ydata[i] = np.array([y, PL])
        i += 1
    return ydata

def scanZ(z_current, deltaZ, zSteps): #scan x FSM; returns z vs PL

    z_scan = np.linspace(z_current-deltaZ, z_current+deltaZ, zSteps)
    zdata = np.zeros(len(z_scan), 2)
    i=0

    for z in z_scan:
        stage.move_absolute(z) #set z position
        time.sleep(0.005) #let stage settle

        #okay read out PL
        data = reader.read(timeperepoch)
        PL = (data[0]/data[1]/t_duration) #mean of counts per nanosecond

        #package data
        zdata[i] = np.array([z, PL])
        i += 1
    return zdata

def gaussian1D(x, a, xo, sigma, b): #general 1D gaussian
    return a*np.exp(-(x-xo)**2/(2*sigma**2)) + b

def pos_max(scan_data): #returns the position of max PL
    p0 = [] #fill in initial guess once I have some real data...
    popt, pcov = curve_fit(gaussian1D, scan_data[0], scan_data[1])
    return popt[1]

#create a routine where we do an X scan, fix X, then Y scan, Y, then scan over Z at that spot.
def fixDrift(x_current, y_current, z_current, deltaX, deltaY, deltaZ, xSteps, ySteps, zSteps): #returns positions we set...

    xdata = scanX(x_current, deltaX, xSteps)  #scan over x
    xposMax = pos_max(xdata)  #fit x PL data to find spot again
    task_x_AO.write(xposMax) #set x position
    time.sleep(0.005) #let FSM settle

    ydata = scanY(y_current, deltaY, ySteps)  #scan over x and y
    yposMax = pos_max(ydata)  #fit x PL data to find spot again
    task_y_AO.write(yposMax) #set x position
    time.sleep(0.005) #let FSM settle

    zdata = scanZ(z_current, deltaZ, zSteps) #scan over z
    zposMax = pos_max(zdata)
    stage.move_absolute(zposMax)    #write zposMax to stage
    time.sleep(0.005) #let stage settle

    return xposMax, yposMax, zposMax  #return where we set the values....

# PLdata = np.zeros((Nepochs, 4)) #to hold x, y, and z and counts....

try:

    #start at a good position
    # xpos, ypos, zpos = fixDrift(xint, yint, zint, deltaX, deltaY, deltaZ, xSteps, ySteps, zSteps) #if we want different initial drift correction scans we can modify the steps/deltas here...may want larger/finder search area to get best intial position...

    # i_driftcounter = 0 #can use for controlling when to correct drift
    #
    # start_drift_timer = time.perf_counter()


    stage.move_absolute(0.440)
    # stage.move_absolute(0.468616)
    # stage.close()
    # sys.exit()
    numofsteps = 100
    PLdata = np.zeros((numofsteps, 2))
    #
    for i_epoch in range(numofsteps):
        if ready:
            sync.startFor(int(0.5*1E12)) #in ps...
            sync.waitUntilFinished()
            data = countrate.getData()
    #
    # #
            stage.move_relative(0.00025) #in mm
            time.sleep(0.005)
            pos = stage.return_cur_pos()
            print(round(pos * 1000, 3), round(data[0] / 1000, 2))
            ready = stage.wait_for_ready(timeout=10)
            PLdata[i_epoch] = np.array([round(pos * 1000, 3), round(data[0] / 1000, 2)])
            time.sleep(0.005)
            countrate.clear()
    # #
    stage.go_to_zero()
    stage.close()

    dataFile = open(dataFileName, 'w')
    for line in PLdata:
        dataFile.write("%0.2f\t%0.2f\n" % tuple(line))
    dataFile.close()


    PBctl.pb_init()
    PBctl.pb_reset()
    PBctl.pb_close()
    sys.exit()
    #


        # i_driftcounter += 1
        # driftTracker = (time.perf_counter() - start_drift_timer)/60 #convert to minutes...

        # if i_driftcounter == Ndrift: #alternative method for correcting drift...
        # if  driftTracker >= correctDriftTime:
        #     xpos, ypos, zpos = fixDrift(xpos, ypos, zpos, deltaX, deltaY, deltaZ, xSteps, ySteps, zSteps)
        #     print('Drift corrected!: ', xpos, ypos, zpos)
        #     start_drift_timer = time.perf_counter() #reset timer for drift correction


    #record data
    # dataFile = open(dataFileName, 'w')
    # for line in PLdata:
    #     dataFile.write("%0.5f\t%0.5f\t%0.5f\t%0.5f")
    # dataFile.close
    #
    # #save this script for parameters
    # with open(dataFileName+ 'params' + '.txt') as f:
    #     f.write(open(sys.argv[0]).read())
    #     f.close


except KeyboardInterrupt:
    print('User cancelled. Quitting...')
    stage.close()
#       #save all data  - saves with columns of (x requested | y requested | x actual | y actual | counts (units of cts/s))
#     dataFile = open(dataFileName, 'w')
#     for line in PLdata:
#         dataFile.write("%0.5f\t%0.5f\t%0.5f\t%0.5f")
#     dataFile.close
#
#     #save this script for parameters
#     with open(dataFileName+ 'params' + '.txt') as f:
#         f.write(open(sys.argv[0]).read())
#         f.close
    
    PBctl.pb_init()
    PBctl.pb_reset()
    PBctl.pb_close()
    sys.exit()

#use during normal circumstances except when actively testing - if any errors everything will shut down, but without any error codes...
except Exception:
    print('Error... Quitting...')
    stage.close()
    #save all data  - saves with columns of (x requested | y requested | x actual | y actual | counts (units of cts/s))
    # dataFile = open(dataFileName, 'w')
    # for line in PLdata:
    #     dataFile.write("%0.5f\t%0.5f\t%0.5f\t%0.5f")
    # dataFile.close

    #save this script for parameters
    # with open(dataFileName+ 'params' + '.txt') as f:
    #     f.write(open(sys.argv[0]).read())
    #     f.close
    # PBctl.pb_init()
    # PBctl.pb_reset()
    # PBctl.pb_close()
    # sys.exit()
    # #














#SCRAPS############################################





# ########################################################################################################################################################

# # #set up iterators
# # i_x = 0
# # i_y = 0
# # i = 0

# # #array to hold everything
# # alldata = np.zeros([xSteps*ySteps, 5])


# # #set up plot
# # plt.ion() #allows interactive plot of updating
# # # X, Y = np.meshgrid(x_scan,y_scan)
# # fig, ax = plt.subplots()
# # CS = ax.pcolormesh(X,Y, dataPL, cmap = plt.colormaps['inferno'] )
# # fig.colorbar(CS, ax=ax, label = 'counts (cts/s)')

# # # setting labels
# # plt.xlabel("x")
# # plt.ylabel("y")


# try:
#     #start experiment
#     for x in x_scan:  #set x position
#         task_x_AO.write(x)
#         time.sleep(0.005) #pause for 5 ms to allow for FSM to set (per manual 5 ms settling time for 1 mrad step)

#         for y in y_scan: #set y position
#             task_y_AO.write(y)
#             time.sleep(0.005) #pause for 5 ms to allow for FSM to set (per manual 5 ms settling time for 1 mrad step)

#             #now readout position
#             xpos = task_x_AI()
#             ypos = task_y_AI()

#             #okay time to readout PL
#             data = reader.read(timeperepoch) # [0] is the sum of counts; [1] is how many repeats actually happened...
#             dataPL[i_x, i_y] = data[0]/data[1] #mean of counts 

#             #package data
#             alldata[i,:] = np.array([x, y, xpos, ypos, dataPL[i_x, i_y]])

#             i_y += 1
#             i += 1
        
#     np.flip(y_scan) #reverse y_scan so we do not have to move as far...

        
#     CS.set_array(dataPL/t_duration) #update plot...
#     CS.autoscale()
#     fig.canvas.draw()
#     fig.canvas.flush_events()

#     i_x += 1 
        
#     plt.ioff()
#     plt.show() #leaves up plot...


#     #save all data  - saves with columns of (x requested | y requested | x actual | y actual | counts (units of cts/s))
#     dataFile = open(dataFileName, 'w')
#     for line in alldata:
#         dataFile.write("%0.5f\t%0.5f\t%0.5f\t%0.5f\t%0.5f")
#     dataFile.close

#     #save this script for parameters
#     with open(dataFileName+ 'params' + '.txt') as f:
#         f.write(open(sys.argv[0]).read())
#         f.close


# except KeyboardInterrupt:
#     print('User cancelled. Quitting...')
#       #save all data  - saves with columns of (x requested | y requested | x actual | y actual | counts (units of cts/s))
#     dataFile = open(dataFileName, 'w')
#     for line in alldata:
#         dataFile.write("%0.5f\t%0.5f\t%0.5f\t%0.5f\t%0.5f")
#     dataFile.close

#     #save this script for parameters
#     with open(dataFileName+ 'params' + '.txt') as f:
#         f.write(open(sys.argv[0]).read())
#         f.close
    
#     PBctl.pb_init()
#     PBctl.pb_reset()
#     PBctl.pb_close()
#     sys.exit()

# #use during normal circumstances except when actively testing - if any errors everything will shut down, but without any error codes...
# except Exception:
#     print('Error... Quitting...')
#     #save all data  - saves with columns of (x requested | y requested | x actual | y actual | counts (units of cts/s))
#     dataFile = open(dataFileName, 'w')
#     for line in alldata:
#         dataFile.write("%0.5f\t%0.5f\t%0.5f\t%0.5f\t%0.5f")
#     dataFile.close

#     #save this script for parameters
#     with open(dataFileName+ 'params' + '.txt') as f:
#         f.write(open(sys.argv[0]).read())
#         f.close
#     PBctl.pb_init()
#     PBctl.pb_reset()
#     PBctl.pb_close()
#     sys.exit()





# # def updateSequenceArgs():
# # 	sequenceArgs = [t_duration]
# # 	return sequenceArgs

# # def updateExpParamList():
# 	# expParamList =  []
# 	# return expParamList

# #plot.... shift this around to either plot after each epoch or after each x values (line) -- the sleep time for settling the FSM should be enough for plot update...without need for pause
# #plt.matshow(1e6*dataPL/(t_duration)) #convert cts to cts/s for plot
# #plt.colorbar(label= 'counts per s')



# plt.ion() #allows interactive plot of updating
# X, Y = np.meshgrid(x_scan,y_scan)
# fig, ax = plt.subplots()
# CS = ax.pcolormesh(X,Y, dataPL, cmap = plt.colormaps['inferno'] )
# fig.colorbar(CS, ax=ax, label = 'counts (cts/s)')



# def gaussian2D(xy, a, xo, yo, sigma_x, sigma_y, b):
#     x, y = xy #package
#     return a* np.exp(-((x - xo) ** 2 / (2 * sigma_x ** 2) + (y - yo) ** 2 / (2 * sigma_y ** 2))) + b

# # def xy_max(xydata): #returns the x,y position of max PL...
# #     p0 = [] #fill in initial guess...
# #     popt, pov = curve_fit(gaussian2D, (xydata[0], xydata[1]), xydata[4], p0 = p0)
# #     return popt[1], popt[2]


# def scanXY(x_scan,y_scan): #function to scan over x and y (FSM) 
#     #set up iterators
#     i_x = 0
#     i_y = 0
#     i = 0
#     xydata = np.zeros([xSteps*ySteps, 5])
#     for x in x_scan:  #set x position
#         task_x_AO.write(x)
#         time.sleep(0.005) #pause for 5 ms to allow for FSM to set (per manual 5 ms settling time for 1 mrad step)

#         for y in y_scan: #set y position
#             task_y_AO.write(y)
#             time.sleep(0.005) #pause for 5 ms to allow for FSM to set (per manual 5 ms settling time for 1 mrad step)

#             #now readout position
#             xpos = task_x_AI()
#             ypos = task_y_AI()

#             #okay time to readout PL
#             data = reader.read(timeperepoch) # [0] is the sum of counts; [1] is how many repeats actually happened...
#             PL = (data[0]/data[1]/t_duration) #mean of counts per nanosecond 

#             #package data
#             xydata[i] = np.array([x, y, xpos, ypos, PL])

#             i_y += 1
#             i += 1
            
#         np.flip(y_scan) #reverse y_scan so we do not have to move as far...
#         i_x += 1 

#         CS.set_array(dataPL/t_duration) #update plot...
#         CS.autoscale()
#         fig.canvas.draw()
#         fig.canvas.flush_events()
                
#     plt.ioff()
#     plt.show() #leaves up plot...

#     return xydata
