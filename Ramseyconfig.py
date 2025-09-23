#Imports
import numpy as np
from time import localtime, strftime
from connectionConfig import *
ns = 1
us = 1000
ms = 1e6



# -------------------------  USER INPUT  ---------------------------------------#
# Path to folder where data will be saved:
savePath = "C:\\Users\mnk35\OneDrive - NIST\data\PDMR\\"

# File name
saveFileName = "Ramsey_"
filedescript = "test"

#FSM position:-----------------------------------------------------
x_pos = 0 #in um
y_pos = -30 #in um

#Delay scan parameters:-------------------------------------------------------------
t_piby2 = 50*ns #pi/2 pulse duration
startTau = 105*ns #Start delay duration (ns) this needs to be more than twice the t_piby2 (pi over two pulse duration)
endTau = 2500*ns #End delay duration (ns)
microwaveFrequency = 2.742747e9 - 2e6 #MW frequency (Hz)
microwavePower = 18 #Microwave power output

#Laser parameters:-------------------------------------------------------------
t_laser = 2*us # Initialization pulse duration
t_readout = 300*ns  #amount of readout time (switches open)
t_readoutDelay = 50*ns #delay between signal sent to PB of laser and when to start detecting to account for instrumental delays


#OBED parameters:----------------------------------------------------
T2star_guess_low = 250  #user guesses the T2
T2star_guess_high = 1500 #user estimates how well they know the T2
f_guess_low = 0.5e6
f_guess_high = 3e6
noiseunknown = False #when True OBED finds noise level, if False takes value from noiselevel below...
noisebeta = 0.015 #when noiseunknown == True, this is the parameter of the exponential distribution for the noise level...
noiselevel = 0.0025 #when noiseunknown == False, this is the noise level - ie std of the contrast. Note this will vary for different experimental conditions, but it is better to **overestimate** the noise...
optimal = True
pickiness = 20
expTime = 10 #in mins
timeLimited = False #if True experiment runs for expTime. if False will run for the N_scanPts
driftCorrect = False
scannedExperiment = False


#Averaging parameters:----------------------------------------------------
N_samples = 40000 #Number of average at each scan point - need a minimum to build up high enough SNR to get good parameter estimates, but doing too many will waste time on perhaps unimportant scan points
N_scanPts = 250 #Number of iterations (how many times we will choose a new frequency...)
N_OBEDvals = 250 #Sets granularity of the parameter space that the OBED can pull from


#Options:----------------------------------------------------
livePlotUpdate = True
plotPulseSequence = False # Plot pulse sequence option  - set to true to plot the pulse sequence




#------------------------- END OF USER INPUT ----------------------------------#
sequence = 'Ramseyseq'

dx = 5.2*1.89 #um per volt
dy = 5.2*1.29 #um per volt
x_pos /= dx #convert from um to volt
y_pos /= dy #convert from um to volt


if scannedExperiment:
	scannedParam = np.linspace(startTau, endTau, N_scanPts, endpoint=True)
else:
	scannedParam = np.linspace(startTau, endTau, N_OBEDvals, endpoint=True)


#sequence arguments
sequenceArgs = [t_laser, t_readoutDelay, t_piby2, t_readout, endTau]

#Make save file path
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName+filedescript+dateTimeStr +".txt"
paramFileName = savePath + saveFileName+filedescript+dateTimeStr+'_PARAMS'+".txt"
timeFileName = savePath +saveFileName + filedescript+dateTimeStr +'_timing'+ ".txt"
figurename = savePath +saveFileName + filedescript+dateTimeStr

xAxisLabel = 'delay (ns)'

def updateSequenceArgs():
	return sequenceArgs