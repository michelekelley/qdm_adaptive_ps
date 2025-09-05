#for NI USB-6212 DAQ with Optics in Motion Fast Steering Mirror
#creates functions for calling within mainControl for ODMR...
#MK 2024

#Imports
from local_spinapi import ns,us,ms
import os
from time import localtime, strftime
from connectionConfig import *
import PBcontrol as PBctl
import sequenceControl as seqCtl
import matplotlib.pyplot as plt
import numpy as np
import Reader_TT_PL as reader
import nidaqmx 
import time
import NewPort_Conex as stage
from scipy.optimize import curve_fit


#Define stuff
ns = 1.
us = 1000.
ms = 1000000.
t_min = 1e3/PBclk #in ns
sequence = 'PLscanSeq'
dx = 5.2 #um per volt (currently calculated - will measure. this is the lateral translation at the sample per volt for the FSM)
avgtime = 0.05 #in seconds...

#Initial position
xint = 0  #set initial x position, should be taken from previous scan
yint = 0  #set initial y position, should be taken from previous scan
zint = 0  #set initial z position (if need be)

#Drift correction - set distance left and right (ie. voltage) to sweep left and right of current position for drift
deltaX = 2 #um 
deltaY = 2 #um 
deltaZ = 2 #idk 

#steps for drift correction
xSteps = 10 # note in general limited by DAQ ---16 bit resolution on DAQ (65,536 values) note FSM can make steps small as 2 urad with +/-1.5 degrees, suggests 750,000 steps 
ySteps = 10 #^^^  
zSteps = 10 
#---------------------------------#


############################################################################

dataPL = np.zeros((xSteps, ySteps)) #cts/s
dataFSM_x = np.zeros((xSteps, ySteps)) #where the mirror actually is in x
dataFSM_y = np.zeros((xSteps, ySteps)) #where the mirror actually is in y

#Prep DAQ AO
read_task = nidaqmx.Task()
write_task = nidaqmx.Task()

read_task.ai_channels.add_ai_voltage_chan("Dev1/ai0")
read_task.ai_channels.add_ai_voltage_chan("Dev1/ai1")

write_task.ao_channels.add_ao_voltage_chan("Dev1/ao0")
write_task.ao_channels.add_ao_voltage_chan("Dev1/ao1")

#prep time tagger
timetagger = reader.setup()

###########################################################################################


def scanX(avgtime, x_current, deltaX, xSteps, y_current): #scan x FSM; returns x vs PL

    x_scan = np.linspace(x_current-deltaX, x_current+deltaX, xSteps)
    xdata = np.zeros(len(x_scan), 2)
    i=0
    for x in x_scan:
        write_task.write([x, y_current], auto_start=True) #set x position
        time.sleep(0.005) #let FSM settle

        #okay read out PL
        cts = reader.read(timetagger, avgtime) #expects s

        #package data
        xdata[i] = np.array([x, cts])
        i += 1
    
    return xdata

def scanY(avgtime, y_current, deltaY, ySteps, x_current): #scan y FSM; return y vs PL

    y_scan = np.linspace(y_current-deltaY, y_current+deltaY, ySteps)
    ydata = np.zeros(len(y_scan), 2)
    i=0
    for y in y_scan:
        write_task.write([x_current, y], auto_start=True) #set y position
        time.sleep(0.005) #let FSM settle

        #okay read out PL
        cts = reader.read(timetagger, avgtime) #expects s

        #package data
        ydata[i] = np.array([y, cts])
        i += 1
    return ydata

def scanZ(avgtime, z_current, deltaZ, zSteps): #scan stage

    z_scan = np.linspace(z_current-deltaZ, z_current+deltaZ, zSteps)
    zdata = np.zeros(len(z_scan), 2)
    i=0

    for z in z_scan:
        stage.move_absolute(z) #set z position
        time.sleep(0.005) #let stage settle

        #okay read out PL
        cts = reader.read(timetagger, avgtime) #expects s

        #package data
        zdata[i] = np.array([z, cts])
        i += 1
    return zdata

def gaussian1D(x, a, xo, sigma, b): #general 1D gaussian
    return a*np.exp(-(x-xo)**2/(2*sigma**2)) + b

def pos_max(scan_data): #returns the position of max PL
    p0 = [] #fill in initial guess once I have some real data...
    popt, pcov = curve_fit(gaussian1D, scan_data[0], scan_data[1])  
    return popt[1]

def fixDrift(x_current, y_current, z_current, deltaX, deltaY, deltaZ, xSteps, ySteps, zSteps, avgtime): #returns positions we set...


    #Experiment parameters
    t_duration = t_min*round(1*ms/t_min) #can largely ignore - we are using for the "pulse sequence"
 
    #Program pulseblaster..
    sequence = 'PLscanSeq' 
    sequenceArgs = [t_duration]
    PBctl.programPB(sequence=sequence, sequenceArgs=sequenceArgs)
   
   
    # #Prep reader
    # timetagger = reader.setup()

    #convert to voltage for FSM (x and y)....
    x_current /= dx
    y_current /= dx
    deltaX /= dx
    deltaY /= dx
  
    #Do the things...
    xdata = scanX(avgtime, x_current, deltaX, xSteps, y_current)  #scan over x 
    xposMax = pos_max(xdata)  #fit x PL data to find spot again
    write_task.write([xposMax, y_current]) #set x position
    time.sleep(0.005) #let FSM settle

    ydata = scanY(avgtime, y_current, deltaY, ySteps, xposMax)  #scan over y, but have x at its new correct position
    yposMax = pos_max(ydata)  #fit x PL data to find spot again
    write_task.write([xposMax, yposMax]) #set x position
    time.sleep(0.005) #let FSM settle

    zdata = scanZ(avgtime, z_current, deltaZ, zSteps) #scan over z
    zposMax = pos_max(zdata)
    stage.move_absolute(zposMax)    #write zposMax to stage
    time.sleep(0.005) #let stage settle 

    return xposMax, yposMax, zposMax  #return where we set the values....
