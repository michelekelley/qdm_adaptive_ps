#for NI USB-6212 DAQ with Optics in Motion Fast Steering Mirror 
#by Michele Kelley 2025

#Use this program to readout counts

#Imports
from time import localtime, strftime, perf_counter
from pulsestreamer import PulseStreamer, Sequence
import pulsebuilder
import matplotlib.pyplot as plt
import numpy as np
import sys
from connectionConfig import *
import nidaqmx
from nidaqmx.constants import AcquisitionType, CountDirection, Edge

ns = 1
us = 1e3
ms = 1e6

#definitions
dx = 5.2*1.89 #um per volt
dy = 5.2*1.29 #um per volt

###########################################################
# START OF USER INPUT #
###########################################################

#Set FSM position (in um)
x_center = 0
y_center = -40

#Experiment parameters
avgtime = 100 #average time in ms
t_duration = round(avgtime*ms) #send this to PB
t_duration_seconds = t_duration*1e-9# convert from ns to seconds
freq = 1/t_duration_seconds

#program pulsestreamer
ps = PulseStreamer('169.254.8.2')
sequence = ps.createSequence()
channels, duration = pulsebuilder.makeSequence('PLscanSeq', [t_duration])  # generate pulse sequence
for channel, pattern in channels.items():  # iterate over the channels
    channel = int(eval(channel))  # pulling the dict key and evaluating as labelled in connectionConfig
    sequence.setDigital(channel=channel, channel_sequence=pattern)
# now stream it
ps.stream(seq=sequence, n_runs=-1)  # repeat indefinitely!


#create plot!
plt.ion() #turn on interactive mode
fig, ax = plt.subplots(figsize= (10,8))
line, = ax.plot([],[])
ax.set_ylabel('MHz')
ax.tick_params(axis='y', labelsize=18)

counterdata = np.zeros(int(1e6))
#now do scan
try:
    with nidaqmx.Task() as write_x_task, nidaqmx.Task() as write_y_task, nidaqmx.Task() as counter_task:

        write_x_task.ao_channels.add_ao_voltage_chan("Dev1/ao0")
        write_y_task.ao_channels.add_ao_voltage_chan("Dev1/ao1")

        write_x_task.write(x_center/dx)
        write_y_task.write(y_center/dy)

        #set up counter 1 to read the counts
        counting = counter_task.ci_channels.add_ci_count_edges_chan('Dev1/ctr1', initial_count = 0) #add counter channel
        counting.ci_count_edges_term = "/Dev1/PFI1" #tell it that I want that counter channel on PFI1; that is where I actually put the output of the SPCM
        counter_task.timing.cfg_samp_clk_timing(freq, source="/Dev1/PFI0", active_edge=Edge.FALLING, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=2) #I want to take 2 samples on demand when I see an edge rising from PFI0 (aka my PB DAQ channel)
        # counting.ci_thresh_voltage(1.5) #change threshold voltage??? could also change to falling edge (0.8 V)

        counter_task.start() #start counter

        i = 0
        while i<int(1e6):

            #get PL
            raw_counts = counter_task.read(2) #read two samples
            countrate = (raw_counts[1]-raw_counts[0])/t_duration_seconds #calculate rate
            countrate /= 1e6
            counterdata[i] = countrate

            if i<50:
                line.set_data(np.arange(i),counterdata[0:i])
            else:
                line.set_data(np.arange(i, i+50), counterdata[i-50:i])
            ax.relim()
            ax.autoscale_view()
            fig.canvas.draw()
            fig.canvas.flush_events()
            plt.pause(0.05)
            
            print(round(countrate,3))

            i += 1


        counter_task.stop()
        write_x_task.stop()
        write_y_task.stop()
        ps.reset()




except KeyboardInterrupt:
    ps.reset()

    counter_task.stop()
    write_x_task.stop()
    write_y_task.stop()



except Exception:
    print('something went wrong :(((')
    ps.reset()
    counter_task.stop()
    write_x_task.stop()
    write_y_task.stop()

