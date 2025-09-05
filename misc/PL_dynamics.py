#MK 2025

#The purpose of this script is to measure the dynamics of the PL from the color centers
#We monitor the dynamics starting when the laser is first turned on.

from time import localtime, strftime
from connectionConfig import *
import PBcontrol as PBctl
import sequenceControl as seqCtl
import matplotlib.pyplot as plt
import numpy as np
import misc.Reader_TT_dynamics as reader
import nidaqmx 
import sys
# import time

ns = 1.
us = 1000.
ms = 1000000.
t_min = 1e3/PBclk #in ns
sequence = 'PLdynamicsSeq'
dx = 5.2 #um per volt (currently calculated - will measure. this is the lateral translation at the sample per volt)


########################################################### 
# START OF USER INPUT #
###########################################################

#Save info
saveFileName = "PLscan_tests"
savePath = "M:\\Michele Kelley\\tests\\"
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName + dateTimeStr

#Experiment parameters
t_duration = t_min*round(5*us/t_min) #how long the laser will be on (this is the time course we are exploring the dynamics)
avgtime = 200  #how long to average in seconds!
binwidth = 10 #bin size in ns
t_delay = t_min*round(30*ns/t_min) #hard coded delay before start counting photons to account for hardware delays
t_buffer = t_min*round(70*ns/t_min) #pad a lil on the end to capture decay - may have interesting dynamics
t_rep = t_min*round(1*ms/t_min) #total rep time - allows for relaxation in the dark to reset spin states...
xpos = 0
ypos = 0


#histogram stuffs - keeping the bin_size the same..
t_seq = t_duration + t_buffer #these two are how long we want our reader window to be
n_bins = round(t_seq/binwidth)



#Setup PB
PBchannels = {'AOM': AOM,  'DAQ': DAQ, 'STARTtrig': STARTtrig}
sequenceArgs = [t_duration]
PBctl.programPB(sequence=sequence, sequenceArgs=sequenceArgs)

#Setup Reader
timetagger = reader.setup()


try:

    # Prep DAQ
    with nidaqmx.Task() as read_task, nidaqmx.Task() as write_task:
        read_task.ai_channels.add_ai_voltage_chan("Dev1/ai0")
        read_task.ai_channels.add_ai_voltage_chan("Dev1/ai1")

        write_task.ao_channels.add_ao_voltage_chan("Dev1/ao0")
        write_task.ao_channels.add_ao_voltage_chan("Dev1/ao1")

        write_task.write([xpos/dx, ypos/dx],auto_start=True) #set position of FSM


        counts, bins = reader.read(timetagger, n_bins=n_bins, binwidth=binwidth, avgtime=avgtime)

        alldata = np.array([counts, bins])



        PBctl.pb_init()
        PBctl.pb_reset()
        PBctl.pb_close()

        plt.plot(bins, counts)


        # plt.ioff()
        plt.show() #leaves up plot...



except KeyboardInterrupt:
    print('User cancelled. Quitting...')
      
    dataFile = open(dataFileName + '.txt', 'w')
    for line in alldata:
        dataFile.write("%0.5f\t%0.5f" % tuple(line))
    dataFile.close()

    #save this script for parameters
    with open(dataFileName+ 'params' + '.txt', 'w') as f:
        f.write(open(sys.argv[0]).read())
        f.close()

    PBctl.pb_init()
    PBctl.pb_reset()
    PBctl.pb_close()
    sys.exit()

#use during normal circumstances except when actively testing - if any errors everything will shut down, but without any error codes...
except Exception:
    print('Error... Quitting...')
    #save all data  
    dataFile = open(dataFileName + '.txt', 'w')
    for line in alldata:
        dataFile.write("%0.5f\t%0.5f" % tuple(line))
    dataFile.close()

    #save this script for parameters
    with open(dataFileName+ 'params' + '.txt', 'w') as f:
        f.write(open(sys.argv[0]).read())
        f.close()

    PBctl.pb_init()
    PBctl.pb_reset()
    PBctl.pb_close()
    sys.exit()


















#### Stuffs to make plotter run.....

scannedParam = np.array([t_duration])


def updateSequenceArgs():
	sequenceArgs = np.array([t_duration])
	return sequenceArgs

def updateExpParamList():
	expParamList = ['t_duration', t_duration]
	return expParamList