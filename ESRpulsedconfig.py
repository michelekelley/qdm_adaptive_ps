#Imports
import numpy as np
from time import localtime, strftime
from connectionConfig import *
ns = 1
us = 1000


#-------------------------  USER INPUT  ---------------------------------------#
# Path to folder where data will be saved:
savePath = "M:\Michele Kelley\Data\GD6\\"

# File name for data file
saveFileName = "ESRpulsed_"
filedescript = "single_"

# Microwave scan parameters:----------------------------------------------------
startFreq = 2.60e9 #sets min of frequency of available points(in Hz)
endFreq = 2.83e9 #sets min of frequency of available points (in Hz)
microwavePower = 10 #Microwave going to device in dbm
t_pi = 146*ns #pi pulse duration

#Laser parameters:----------------------------------------------------
t_AOM = 3*us # Initialization pulse duration
t_readout = 300*ns  #amount of readout time (switches open)
t_readoutDelay = 90*ns #delay between signal sent to PB of laser and when to start detecting to account for instrumental delays

#OBED parameters:----------------------------------------------------
n_peaks = 1 #how many resonance peaks it should be looking for
f_guess_min = np.array([2.60e9]) #np.array([2.75e9, 2.81e9, 2.87e9, 2.93e9]) #here user gives best guess of resonance frequencies
f_guess_max = np.array([2.83e9]) #np.array([2.80e9, 2.86e9, 2.92e9, 2.98e9 ]) #here user gives estimate of how well they know the resonance frequency
f_center = 2.86e9 #set center frequency - the approximate ZF splitting
noiseunknown = False #when True OBED finds noise level, if False takes value from noiselevel below...
noisebeta = 0.0025 #when noiseunknown == True, this is the parameter of the exponential distribution for the noise level...
noiselevel = 0.008 #when noiseunknown == False, this is the noise level - ie std of the background. Note this will vary for different experimental conditions, but it is better to **overestimate** the noise...
optimal = True
pickiness = 5
expTime = 2 #in mins
timeLimited = False #if True experiment runs for expTime. if False will run for the N_scanPts
scannedExperiment = False #run as a scanned experiment (not adaptive)


#FSM position:-----------------------------------------------------
x_pos = -40.5#in um
y_pos = 18.9#in um 

#Laser parameters:----------------------------------------------------
t_AOM = 3*us # Initialization pulse duration
t_readout = 300*ns  #amount of readout time (switches open)
t_readoutDelay = 90*ns #delay between signal sent to PB of laser and when to start detecting to account for instrumental delays


#Averaging parameters:----------------------------------------------------
N_samples = 500 #Number of average at each scan point - need a minimum to build up high enough SNR to get good parameter estimates, but doing too many will waste time on perhaps unimportant scan points
N_scanPts = 200 #Number of iterations (how many times we will choose a new frequency...)
N_OBEDvals = 400 #Sets granularity of the parameter space that the OBED can pull from

#Options:----------------------------------------------------
livePlotUpdate = True
plotPulseSequence = False # Plot pulse sequence option  - set to true to plot the pulse sequence
driftCorrect = False

#------------------------- END OF USER INPUT ----------------------------------#
sequence = 'ESRpulsedseq'
dx = 5.2*1.89 #um per volt
dy = 5.2*1.29 #um per volt
x_pos /= dx #convert from um to volt
y_pos /= dy #convert from um to volt

if scannedExperiment:
	scannedParam = np.linspace(startFreq, endFreq, N_scanPts, endpoint=True)
else:
	scannedParam = np.linspace(startFreq, endFreq, N_OBEDvals, endpoint=True)

#Sequence args
sequenceArgs =[t_AOM, t_readoutDelay, t_pi, t_readout]

#Make save file path
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName+filedescript+dateTimeStr +".txt"
paramFileName = savePath + saveFileName+filedescript+dateTimeStr+'_PARAMS'+".txt"
timeFileName = savePath +saveFileName + filedescript+dateTimeStr +'_timing'+ ".txt"

def updateSequenceArgs():
	return sequenceArgs
	
