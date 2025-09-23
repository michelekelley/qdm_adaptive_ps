#Imports
import numpy as np
from time import localtime, strftime
from connectionConfig import *
ns = 1
us = 1000


#-------------------------  USER INPUT  ---------------------------------------#
# Path to folder where data will be saved:
savePath  = "C:\\Users\mnk35\OneDrive - NIST\data\PDMR\\"

# File name for data file
saveFileName = "ESR_"
filedescript = "PDMR_A3_overlapped_priors_"

#FSM position:-----------------------------------------------------
x_pos = 0 #in um
y_pos = -40 #in um

# Microwave scan parameters:----------------------------------------------------
startFreq = 2.65e9 #sets min of frequency of available points(in Hz)
endFreq = 2.89e9 #sets min of frequency of available points (in Hz)
microwavePower = 10 #Microwave going to device in dbm

#Laser parameters:----------------------------------------------------
t_duration = 100*us #how long laser is on per readout - so entire sequence will be twice t_duration!!!

#OBED parameters:----------------------------------------------------
n_peaks = 4 #how many resonance peaks it should be looking for
f_guess_min =np.array([2.70e9, 2.70e9, 2.82e9, 2.82e9]) #here user gives best guess of resonance frequencies
f_guess_max = np.array([2.78e9, 2.78e9, 2.88e9, 2.88e9 ]) #here user gives estimate of how well they know the resonance frequency
f_center = 2.86e9 #set center frequency - the approximate ZF splitting
noiseunknown = False #when True OBED finds noise level, if False takes value from noiselevel below...
noisebeta = 0.0025 #when noiseunknown == True, this is the parameter of the exponential distribution for the noise level...
noiselevel = 0.003 #now an inital guess! will extract from real counts (assume sqrt(N) ie shot noise limited :) )#when noiseunknown == False, this is the noise level - ie std of the background. Note this will vary for different experimental conditions, but it is better to **overestimate** the noise...
optimal = True
pickiness = 5 #only used if non-optimal. adds randomness to setting selection by flatting the utility function
expTime = 2 #in mins
timeLimited = False #if True experiment runs for expTime. if False will run for the N_scanPts
scannedExperiment = False #run as a scanned experiment (not adaptive)


#Averaging parameters:----------------------------------------------------
N_samples = 1000 #Number of average at each scan point - need a minimum to build up high enough SNR to get good parameter estimates, but doing too many will waste time on perhaps unimportant scan points
N_scanPts = 200 #Number of iterations (how many times we will choose a new frequency...)
N_OBEDvals = 200 #Sets granularity of the parameter space that the OBED can pull from

#Options:----------------------------------------------------
livePlotUpdate = True
plotPulseSequence = False # Plot pulse sequence option  - set to true to plot the pulse sequence
driftCorrect = False

#------------------------- END OF USER INPUT ----------------------------------#
sequence = 'ESRseq'
dx = 5.2*1.89 #um per volt
dy = 5.2*1.29 #um per volt
x_pos /= dx #convert from um to volt
y_pos /= dy #convert from um to volt

if scannedExperiment:
	scannedParam = np.linspace(startFreq, endFreq, N_scanPts, endpoint=True)
else:
	scannedParam = np.linspace(startFreq, endFreq, N_OBEDvals, endpoint=True)

#Sequence args
sequenceArgs = [t_duration]

#Make save file path
dateTimeStr = strftime("%Y-%m-%d_%Hh%Mm%Ss", localtime())
dataFileName = savePath + saveFileName+filedescript+dateTimeStr +".txt"
paramFileName = savePath + saveFileName+filedescript+dateTimeStr+'_PARAMS'+".txt"
timeFileName = savePath +saveFileName + filedescript+dateTimeStr +'_timing'+ ".txt"
figurename = savePath +saveFileName + filedescript+dateTimeStr

xAxisLabel = 'Frequency (GHz)'

def updateSequenceArgs():
	return sequenceArgs
	
