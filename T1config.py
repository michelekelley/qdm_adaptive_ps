#Imports
import numpy as np
from time import localtime, strftime
from connectionConfig import *
ns = 1
us = 1e3
ms = 1e6


#-------------------------  USER INPUT  ---------------------------------------#
# Path to folder where data will be saved:
savePath = "M:\Michele Kelley\Data\\"

# File name for data file
saveFileName = "T1_"
filedescript = "GD4_"

#FSM position:-----------------------------------------------------
x_pos = 0#in um
y_pos = 0#in um

#Delay scan parameters:-------------------------------------------------------------
t_pi = 115*ns #pi pulse duration
startTau = 1.5*us #Start delay duration (ns) must be greater than the (t_readoutDelay + 1 us)
endTau = 20*ms #End delay duration (ns)
N_scanPts = 10 #Number of iterations
microwaveFrequency = 2.70435884e9 #MW frequency (Hz)
microwavePower = 10 #Microwave power output

#Laser parameters:-------------------------------------------------------------
t_laser = 6*us # Initialization pulse duration
t_readout = 600*ns  #amount of readout time (switches open)
t_readoutDelay = 90*ns #delay between signal sent to PB of laser and when to start detecting to account for instrumental delays

#OBED parameters:----------------------------------------------------
T1_guess_low = 3*ms #
T1_guess_high= 10*ms #
noiseunknown = False #when True OBED finds noise level, if False takes value from noiselevel below...
noisebeta = 0.015 #when noiseunknown == True, this is the parameter of the exponential distribution for the noise level...
noiselevel = 0.0045 #when noiseunknown == False, this is the noise level - ie std of the contrast. Note this will vary for different experimental conditions, but it is better to **overestimate** the noise...
optimal = True
pickiness = 1
expTime = 10 #in mins
timeLimited = False #if True experiment runs for expTime. if False will run for the N_scanPts
driftCorrect = False
scannedExperiment = True


#Averaging parameters:----------------------------------------------------
N_samples = 6000 #Number of average at each scan point - need a minimum to build up high enough SNR to get good parameter estimates, but doing too many will waste time on perhaps unimportant scan points
N_scanPts = 100000 #Number of iterations (how many times we will choose a new frequency...)
N_OBEDvals = 40 #Sets granularity of the parameter space that the OBED can pull from
expTime = 5*60  #in mins
timeLimited = True #if True experiment runs for expTime. if False will run for the N_scanPts

#Options:----------------------------------------------------
livePlotUpdate = True
plotPulseSequence = True# Plot pulse sequence option  - set to true to plot the pulse sequence


#------------------------- END OF USER INPUT ----------------------------------#
sequence = 'T1seq'

dx = 5.2*1.89 #um per volt
dy = 5.2*1.29 #um per volt
x_pos /= dx #convert from um to volt
y_pos /= dy #convert from um to volt


if scannedExperiment:
	scannedParam = np.linspace(startTau, endTau, N_scanPts, endpoint=True)
else:
	scannedParam = np.linspace(startTau, endTau, N_OBEDvals, endpoint=True)


#sequence arguments
sequenceArgs = [t_laser, t_readoutDelay, t_pi, t_readout, endTau]

#Make save file path
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName+filedescript+dateTimeStr +".txt"
paramFileName = savePath + saveFileName+filedescript+dateTimeStr+'_PARAMS'+".txt"
timeFileName = savePath +saveFileName + filedescript+dateTimeStr +'_timing'+ ".txt"

def updateSequenceArgs():
	return sequenceArgs