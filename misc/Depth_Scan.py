#for NI USB-6212 DAQ with Optics in Motion Fast Steering Mirror and Newport Conex Stage
#by Michele Kelley 2025

#Use this program to create PL vs z (depth)

#Imports
from local_spinapi import ns,us,ms
from time import localtime, strftime, perf_counter
import NewPort_Conex as stage
from connectionConfig import *
import PBcontrol as PBctl
import matplotlib.pyplot as plt
import numpy as np
import sys
import nidaqmx
from nidaqmx.constants import AcquisitionType, CountDirection, Edge


#definitions
t_min = 1e3/PBclk #in ns
sequence = 'PLscanSeq'
dx = 5.2*1.89 #um per volt
dy = 5.2*1.29 #um per volt

###########################################################
# START OF USER INPUT #
###########################################################

#stage com port
port = 'com3'
#setup stage
z_stage = stage.ConexCC(com_port=port, velocity=0.2)
z_stage.read_controller_state()

#enable for different function
#z_stage.set_home_position(###) #enter new position in mm for home!! BE CAREFUL
#z_stage.set_home_here() #set the current position to home
#z_stage.go_to_zero()
# z_stage.move_absolute(0.098958) #enter position in mm!! BE CAREFUL
#z_stage.move_relative(###) #again in mm

#put DO_A_SCAN flag to False if you just want to mess with stage :)
DO_A_SCAN = True
if DO_A_SCAN:
    pass
else:
    z_stage.close()  #Does is remember its home??? IDK
    sys.exit()

#Save info
saveFileName = "PLdepth_DAQ_"
savePath = "C:\\Users\mnk35\OneDrive - NIST\data\GD6"
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName + dateTimeStr

#z-scan parameters
n_steps = 50 #how many steps
depth = 400 #in um - how deep into diamond you want to scan
start_position = 200 #um
stage_steps = np.linspace(start_position*0.001, (start_position+depth)*0.001, n_steps, endpoint=True) #create array for stage; convert from um to mm; THE STAGE TAKES MM !!!!!

#Set FSM position (in um)
x_center = 0
y_center = 0

#Experiment parameters
avgtime = 10 #average time in ms
t_duration = t_min*round(avgtime*ms/t_min) #send this to PB, but make sure the 300 MHz clock can do that...
t_duration_seconds = t_duration*1e-9# convert from ns to seconds
freq = 1/t_duration_seconds

#program pulseblaster...
PBchannels = {'AOM':AOM,'DAQ':DAQ,'STARTtrig':STARTtrig}
sequenceArgs = [t_duration]
PBctl.programPB(sequence=sequence,sequenceArgs=sequenceArgs)

#data arrays for saving
data = np.zeros([n_steps, 3]) #for saving
PLdata = np.zeros(n_steps) #for plotting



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
        counter_task.timing.cfg_samp_clk_timing(freq, source="/Dev1/PFI0", active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=2) #I want to take 2 samples on demand when I see an edge rising from PFI0 (aka my PB DAQ channel)
        # counting.ci_thresh_voltage(1.5) #change threshold voltage??? could also change to falling edge (0.8 V)
        ready = z_stage.wait_for_ready(timeout=5)

        if ready:
            print('set (um) | actual (um) | counts (Hz)')
            i=0
            for x in stage_steps:

                #set stage position
                z_stage.move_absolute(x) #set stage position
                ready = z_stage.wait_for_ready(timeout=60) #wait until there
                pos = z_stage.return_cur_pos() #read actual position

                #get PL
                counter_task.start() #start coutner
                raw_counts = counter_task.read(2) #read two samples
                countrate = (raw_counts[1]-raw_counts[0])/t_duration_seconds #calculate rate
                counter_task.stop()

                #update data and plot
                data[i] = np.array([x, pos, countrate])
                PLdata[i] = countrate


                print(round(x * 1000, 3), round(pos * 1000, 3), round(countrate))
                i+=1

            np.savetxt(dataFileName + '_PL' + '.txt', data, delimiter='\t', fmt='%d')  # PL data

            # create figure
            fig, ax = plt.subplots()
            plt.ylabel('PL (Hz)')
            plt.xlabel('depth (um)')
            plt.scatter(stage_steps*1000, PLdata)

            z_stage.close()
            PBctl.pb_init()
            PBctl.pb_reset()
            PBctl.pb_close()
            plt.ioff()
            plt.savefig(dataFileName+'.png')
            plt.show()



        else:
            print('something went wrong with stage :(((')
            z_stage.close()
            PBctl.pb_init()
            PBctl.pb_reset()
            PBctl.pb_close()

except KeyboardInterrupt:
    z_stage.close()
    PBctl.pb_init()
    PBctl.pb_reset()
    PBctl.pb_close()


except Exception:
    print('something went wrong :(((')
    z_stage.close()
    PBctl.pb_init()
    PBctl.pb_reset()
    PBctl.pb_close()
