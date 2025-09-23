#Imports
import numpy as np
from time import localtime, strftime
from connectionConfig import *
ns = 1
us = 1000


#-------------------------  USER INPUT  ---------------------------------------#
# Path to folder where data will be saved:
savePath  = "C:\\Users\mnk35\OneDrive - NIST\data\PDMR\\"

# File name
saveFileName = "Rabi_"
filedescript = "adaptive_"

#FSM position:-----------------------------------------------------
x_pos = 0 #in um
y_pos = -30 #in um

#MW duration scan parameters:----------------------------------------------------
microwaveFrequency = 2.742747e9  #MW frequency in Hz
startPulseDuration = 0  #sets min pulse duration of available points (in ns)
endPulseDuration = 300*ns #sets max pulse duration of available points (in ns)
microwavePower = 18 #Microwave power output (dBm)

#Laser parameters:-------------------------------------------------------------
t_laser = 2*us #Initialization pulse duration
t_readout = 300*ns  #amount of readout time (switches open)
t_readoutDelay = 50*ns #delay between signal sent to PB of laser and when to start detecting to account for instrumental delays

#OBED parameters:----------------------------------------------------
f_Rabi_guess = 7.0e6 #user guesses the Rabi frequency
f_Rabi_guess_sigma = 4e6 #user estimates how well they know the Rabi frequency
T2star_guess_low = 400  #user guesses the T2*
T2star_guess_high = 1100 # user estimates how well they know the T2*
noiseunknown = False #when True OBED finds noise level, if False takes value from noiselevel below...
noisebeta = 0.008 #when noiseunknown == True, this is the parameter of the exponential distribution for the noise level...
noiselevel = 0.002 #when noiseunknown == False, this is the noise level - ie std of the contrast. Note this will vary for different experimental conditions, but it is better to **overestimate** the noise...
optimal = True
pickiness = 30
expTime = 2 #in mins
timeLimited = False #if True experiment runs for expTime. if False will run for the N_scanPts. Make sure you make enough scan points for how much time...
driftCorrect = False
scannedExperiment = True

#Averaging parameters:----------------------------------------------------
N_samples = 20000 #Number of average at each scan point - need a minimum to build up high enough SNR to get good parameter estimates, but doing too many will waste time on perhaps unimportant scan points
N_scanPts = 75 #Number of iterations (how many times we will choose a new frequency...)
N_OBEDvals = 500 #Sets granularity of the parameter space that the OBED can pull from

#Options:----------------------------------------------------
livePlotUpdate = True
plotPulseSequence = False # Plot pulse sequence option  - set to true to plot the pulse sequence


#Drift Correction for singles:--------------------------------------------------------------------
driftCorrection = False #turn to False for ensembles!
correctAfter = 10 #time in minutes to correct position after...
z_pos = 0 #stage
deltaX = 2  #how far left or right of x_pos to scan
deltaY = 2
deltaZ = 2
xSteps = 10
ySteps = 10
zSteps = 4

#------------------------- END OF USER INPUT ----------------------------------#
sequence = 'RabiSeq'

dx = 5.2*1.89 #um per volt
dy = 5.2*1.29 #um per volt
x_pos /= dx #convert from um to volt
y_pos /= dy #convert from um to volt

if scannedExperiment:
	scannedParam = np.linspace(startPulseDuration, endPulseDuration, N_scanPts, endpoint=True)
else:
	scannedParam = np.linspace(startPulseDuration, endPulseDuration, N_OBEDvals, endpoint=True)


#Sequence args
sequenceArgs = [t_laser, t_readoutDelay, t_readout, endPulseDuration]

#Make save file path
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName+filedescript+dateTimeStr +".txt"
paramFileName = savePath + saveFileName+filedescript+dateTimeStr+'_PARAMS'+".txt"
timeFileName = savePath +saveFileName + filedescript+dateTimeStr +'_timing'+ ".txt"
figurename = savePath +saveFileName + filedescript+dateTimeStr


xAxisLabel = 'MW pulse duration (ns)'

def updateSequenceArgs():
	return sequenceArgs
	
