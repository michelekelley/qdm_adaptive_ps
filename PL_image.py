#for NI USB-6212 DAQ with Optics in Motion Fast Steering Mirror
#by Michele Kelley 

#Use this program to create PL image.

#Imports
from time import localtime, strftime, perf_counter
from connectionConfig import *
from pulsestreamer import PulseStreamer, Sequence
import matplotlib.pyplot as plt
import numpy as np
import sys
import nidaqmx
from nidaqmx.constants import AcquisitionType, CountDirection, Edge
import pulsebuilder

#definitions
sequence = 'PLscanSeq'
dx = 5.2*1.89 #um per volt
dy = 5.2*1.29 #um per volt


########################################################### 
# START OF USER INPUT #
###########################################################

#Save info
saveFileName = "PLscan_A3"
savePath = "C:\\Users\mnk35\OneDrive - NIST\data\PDMR\\"
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName + dateTimeStr

#Experiment parameters
avgtime = 10 #average time in ms  - keep at this value

#Scan parameters
xStepSize = 2 #in um --- Resolution limit is 450nm (Rayleigh criterion for laser and objective)
yStepSize = 2 #

#Set the area of the scan
xFOV = 100 #enter in um (max 104 um)
yFOV = 100 #enter in um (max 104 um)

#Where to center the scan
x_center = 0  #in um
y_center = 0  #in um

###########################################################
# END OF USER INPUT #
###########################################################
#Quick error checking...
t_duration = avgtime*1e6 #convert to ns
t_duration_seconds = t_duration*1e-9# convert from ns to seconds
freq = 1/t_duration_seconds

xFOVmax = 104 #max FOV is 104 um - make sure we do not ask it to do more than it can...
yFOVmax = 104

if xFOVmax < xFOV or yFOVmax < yFOV:
    print('image size requested was too big - reducing to 104 um')

xFOV = min(xFOV, xFOVmax)
yFOV = min(yFOV, yFOVmax)

xSteps = round(xFOV/xStepSize)
ySteps = round(yFOV/yStepSize)

print('Image Size: ', xSteps, ySteps)

#Generate arrays for FSM
x_scan = np.linspace((-xFOV/2)/dx, (xFOV/2)/dx, xSteps, endpoint=True) + x_center/dx  #the voltages sent to FSM x input
y_scan = np.linspace((-yFOV/2)/dy, (yFOV/2)/dy, ySteps, endpoint=True) + y_center/dy  #the voltages sent to FSM y input
x_scan_flipped = np.ascontiguousarray(x_scan[::-1]) #using flip does something weird with ctype pointers -> force to be continuous in memory

#need to add extra end point! due to AI/AO being off a clock cycle...
x_scan_extra = np.append(x_scan, x_scan[-1])
x_scan_flipped_extra = np.append(x_scan_flipped,  x_scan_flipped[-1])

#Create arrays to hold data
dataPL = np.zeros((ySteps, xSteps)) #cts/s
dataFSM_x = np.zeros((ySteps, xSteps)) #where the mirror actually is in x
dataFSM_y = np.zeros((ySteps, xSteps)) #where the mirror actually is in y
alldata = np.zeros([ySteps * xSteps, 5]) #will hold everything for saving...

#program pulsestreamer
ps = PulseStreamer('169.254.8.2')
sequence = ps.createSequence()
channels, duration = pulsebuilder.makeSequence('PLscanSeq', [t_duration])  # generate pulse sequence
for channel, pattern in channels.items():  # iterate over the channels
    channel = int(eval(channel))  # pulling the dict key and evaluating as labelled in connectionConfig
    sequence.setDigital(channel=channel, channel_sequence=pattern)
# now stream it
ps.stream(seq=sequence, n_runs=-1)  # repeat indefinitely!


#set up plot
plt.ion() #allows interactive plot of updating
X, Y = np.meshgrid(x_scan*dx,y_scan*dy)
fig, ax = plt.subplots()
CS = ax.pcolormesh(X, Y, dataPL, cmap = plt.colormaps['inferno'] ) #, vmax = 20000
fig.colorbar(CS, ax=ax, label = 'counts (cts/s)')

# setting labels;
plt.xlabel("x (um)")
plt.ylabel("y (um)")


try:
    #With DAQ, we have PFI0 as the sample clock coming from the PB and PFI1 as the channel counting.
    with (nidaqmx.Task() as read_x_task, nidaqmx.Task() as read_y_task, nidaqmx.Task() as write_x_task,nidaqmx.Task() as write_y_task, nidaqmx.Task() as counter_task):

        #setup "scan" axis (aka x)
        read_x_task.ai_channels.add_ai_voltage_chan("Dev1/ai0") #read on sample clock
        read_x_task.timing.cfg_samp_clk_timing(freq, source="/Dev1/PFI0", active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=xSteps + 1)

        write_x_task.ao_channels.add_ao_voltage_chan("Dev1/ao0")  # write on sample clock
        write_x_task.timing.cfg_samp_clk_timing(freq, source="/Dev1/PFI0", active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=xSteps + 1)
        write_x_task.triggers.start_trigger.cfg_dig_edge_start_trig(read_x_task.triggers.start_trigger.term)

        #setup "step" axis (aka y)
        read_y_task.ai_channels.add_ai_voltage_chan("Dev1/ai1") #read on command
        write_y_task.ao_channels.add_ao_voltage_chan("Dev1/ao1") #write on command

        #set up counter 1 to read the counts
        counting = counter_task.ci_channels.add_ci_count_edges_chan('Dev1/ctr1', initial_count = 0) #add counter channel
        counting.ci_count_edges_term = "/Dev1/PFI1" #tell it that I want that counter channel on PFI1; that is where I actually put the output of the SPCM
        counter_task.timing.cfg_samp_clk_timing(freq, source="/Dev1/PFI0", active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=xSteps+1) #I want to take samples on demand when I see an edge rising from PFI0 (aka my PB DAQ channel)
        counter_task.triggers.arm_start_trigger.trig_type = nidaqmx.constants.TriggerType.DIGITAL_EDGE
        counter_task.triggers.arm_start_trigger.dig_edge_src = read_x_task.triggers.start_trigger.term  #trigger source
        counter_task.triggers.arm_start_trigger.dig_edge_edge = Edge.RISING

        # set up iterators
        i = 0

        #start experiment
        for y in y_scan:

            # print(i+1, 'line of', xSteps)

            #first step
            write_y_task.write(y) #write y
            ypos = read_y_task.read() #read y

            #now scan; will need to flip every other line to scan back and forth
            if i%2 == 0:
                write_x_task.write(x_scan, auto_start=False)
            else:
                write_x_task.write(x_scan_flipped, auto_start=False)

            counter_task.start()  # start the counter task
            write_x_task.start()  # start the write task
            read_x_task.start()  # start the read x task


            xpos = read_x_task.read(xSteps+1) #read the x
            raw_counts = counter_task.read(xSteps+1) #read the counts

            xpos = xpos[1:xSteps + 1]
            # print(np.round(xpos,2))

            write_x_task.stop()
            read_x_task.stop()
            counter_task.stop()

            # now get actual count rates
            countRates = np.zeros(xSteps) #create an array to hold 'em

            for j in range(xSteps):
                   countRates[j] = (raw_counts[j+1]-raw_counts[j])/t_duration_seconds
            # print(np.round(countRates))

            #package for plotting;
            dataPL[i,:] = countRates  # average count rate in cts/s - put in matrix for easier plotting
            if i%2 != 0:
                dataPL[i,:] = np.flip(dataPL[i,:]) #need to flip every other line for plotting...

            # package for saving actual position:
            dataFSM_x[i,:] = xpos
            dataFSM_y[i,:] = np.full(xSteps, ypos)

            CS.set_array(dataPL) #update plot...
            CS.autoscale()
            fig.canvas.draw()
            fig.canvas.flush_events()

            i += 1


        ps.reset()
        plt.savefig(dataFileName+'.png')
        plt.ioff()
        plt.show() #leaves up plot...

    np.savetxt(dataFileName+ '_PL' + '.txt', dataPL, delimiter='\t', fmt='%d') #PL data
    np.savetxt(dataFileName + '_xFSM' + '.txt', dataFSM_x, delimiter='\t', fmt='%0.5f') #actual X position
    np.savetxt(dataFileName + '_yFSM' + '.txt', dataFSM_y, delimiter='\t', fmt='%0.5f') #actual Y position

    #save this script for parameters
    with open(dataFileName+ '_params' + '.txt', 'w') as f:
        f.write(open(sys.argv[0]).read())
        f.close()

except KeyboardInterrupt:
    print('User cancelled. Quitting...')

    np.savetxt(dataFileName+ '_PL' + '.txt', dataPL, delimiter='\t', fmt='%d')
    np.savetxt(dataFileName + '_xFSM' + '.txt', dataFSM_x, delimiter='\t', fmt='%0.5f')
    np.savetxt(dataFileName + '_yFSM' + '.txt', dataFSM_y, delimiter='\t', fmt='%0.5f')

    #save this script for parameters
    with open(dataFileName+ '_params' + '.txt', 'w') as f:
        f.write(open(sys.argv[0]).read())
        f.close()

    ps.reset()
    sys.exit()

#use during normal circumstances except when actively testing - if any errors everything will shut down, but without any error codes...
except Exception as excpt:
    print('Error... Quitting...Exception details:', type(excpt).__name__, '.', excpt)

    np.savetxt(dataFileName+ '_PL' + '.txt', dataPL, delimiter='\t', fmt='%d')
    np.savetxt(dataFileName + '_xFSM' + '.txt', dataFSM_x, delimiter='\t', fmt='%0.5f')
    np.savetxt(dataFileName + '_yFSM' + '.txt', dataFSM_y, delimiter='\t', fmt='%0.5f')

    #save this script for parameters
    with open(dataFileName+ '_params' + '.txt', 'w') as f:
        f.write(open(sys.argv[0]).read())
        f.close()

    ps.reset()
    sys.exit()