# connectionConfig.py
# Copyright 2018 Diana Prado Lopes Aude Craik
# Adapted by Michele Kelley 2025

# Permission is hereby granted, free of charge, to any person 
# obtaining a copy of this software and associated documentation
# files (the "Software"), to deal in the Software without
# restriction, including without limitation the rights to use, copy,
# modify, merge, publish, distribute, sublicense, and/or sell copies
# of the Software, and to permit persons to whom the Software is 
# furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be
# included in all copies or substantial portions of the Software.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
# EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
# MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS
# BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN
# ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
# CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from ctypes import c_uint32
#-------------------------  USER INPUT  ---------------------------------------#

#PulseStreamer Connections ----------------------------------------------
#Enter below the bit numbers of the PulseStreamer channels to which you connect your instruments, according to the definitions below. Example: If you are using the SP18A ESR-PRO Pulseblaster board and chose bit 2 (corresponding to the BNC2 connector on the PulseBlaster board, as shown in figure 10 of the Septermber/2017 version of the PulseBlasterESR-PRO manual) to output the start trigger pulses, you should enter PB_STARTtrig =2.
laserchannel_num = 0
uWchannel_num  = 1
DAQ_signalchannel_num = 2 #signal counts - to switch
DAQ_backgroundchannel_num = 3 #background counts - to switch
DAQ_clockchannel_num = 4 #this is the sample clock - will trigger the DAQ to read the counter channels and the AI voltage from lockin amplifier if doing PDMR!!!


# DAQ Connections-------------------------------------------------------
#Enter below the National Instruments DAQ channels used for data acquisition,as follows:
#DAQ_PDMR is the analog input channel of the DAQ to which you have connected the lockin amplifier output.
#DAQ_SampleClk is channel connected the PB_DAQ_PDMR - this triggers when to take a read of the DAQ analog and counter channels; we will trigger reads for n_samples (sets averages in a single epoch)
#DAQ_StartTrig should be connected to the output of the PB_STARTtrig PulseBlaster channel -- starts off the epoch
#DAQ_CounterSignal is connected to the switch network for signal counts
#DAQ_CounterBackground is connected to the switch network for backgound counts
#DAQ_FSMx sets the voltage to the FSM x channel
#DAQ_FSMy sets the voltage to the FSM y channel

DAQ_PDMR_read = "Dev1/ai1" #connect to lockin amplifier output
DAQ_SampleClk = "PFI0" #connect to PB_DAQ_clock
DAQ_StartTrig = "PFI4" #connect to PB_STARTtrig
DAQ_CounterSignal = 'Dev1/ctr0'
DAQ_Signal = 'PFI1' #connect to PB_DAQ_signal
DAQ_CounterBackground = 'Dev1/ctr1'
DAQ_Background = 'PFI2' #connect to PB_DAQ_background
DAQ_FSMx = '"Dev1/ao0"' #connect to FSM x out
DAQ_FSMy = '"Dev1/ao1"' #connect to FSM y out

#Enter below the maximum sampling rate of your National Instruments DAQ in samples per channel per second:
DAQ_MaxSamplingRate = 400000 #sample every 2.5 us
#Set minVoltage and maxVoltage (in Volts) below to match an AI (analog input) voltage range which is supported by your DAQ and which accommodates the range of voltages output by your photodetector (e.g. the ‘Analog Input’ section of chapter 4 of the NI USB-621x manual version from April 2009 includes a table listing the supported input voltage ranges for the NI DAQ USB-621x series).
minVoltage=-5  #check for PDMR!!!
maxVoltage=5

# TimeTagger Connections------------------------------------------------------
TT_SPAD_INPUT = 1   # Time tagger channel connected to single photon detector
TT_WINDOW = 2       # Time tagger channel connected to sample window TTL
TT_START_TRIG = 3   # Time tagger channel connected to ready TTL pulse

#------------------------- END OF USER INPUT ----------------------------------#

