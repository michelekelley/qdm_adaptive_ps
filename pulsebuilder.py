#Michele Kelley 2025
#This is for working with the Swabian PulseStreamer!
#The timing resolution for the digital channels is 1 ns 

from connectionConfig import *
from pulsestreamer import PulseStreamer
import matplotlib

#For the PulseStreamer we send patterns of highs (1) and lows (0) for the digital channels
#ex. pattern = [(duration_1, 1), (duration_2, 0),.....]
#We need to make sure that the pattern sent to each channel has the same duration

#Other notes
#For Ramsey, Hahn/T2, and pulsed ESR there is NOT an extra delay after the last MW pulse!!!
#For Ramsey, Hahn/T2, and T1 there is padding time added in the middle of the laser pulse to make each sequence the same duration! 
#If the padding appears strangely affect the background counts, can extend the laser pulse so the sampling does not "see" the laser ramp up; 
#Additionally, could be removed from Ramsey and instead added after the second pi/2 pulse since we are not concerned with T1 effects in that sequence..

t_short = 50 #short pulse - used for triggering DAQ reads (which just looks for rising edge)
uWtolaser_delay = 5000 #delay between laser and microwaves to allow singlet decay

def makePLscan_PDMR(t_duration):
    t_total = t_duration
    laserchannel = [(t_duration, 1)] #laser is on the entire time - so keep it high the entire time
    DAQ_clockchannel = [(t_duration-t_short, 0), (t_short, 1)] #just need to trigger read!
    DAQ_signalchannel = [(t_duration, 1)] #switch is open entire time to port photon counts to DAQ counter channel

    #create a dictonary
    channels = {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel}
    return channels, t_total

def makeESRseq_PDMR(t_duration): #for PDMR with DAQ reader
    #t_duration is time for signal part - the total time will be 2*t_duration;
    #this way we have no problems splitting up t_duration perfectly in half

    t_total = 2*t_duration
    laserchannel = [(t_total, 1)] #laser is on the entire time - so keep it high the entire time
    uWchannel = [(t_duration, 1), (t_total-t_duration,0)] #uW are on first half (t_duration) and then off the second half
    DAQ_signalchannel = [(t_duration, 1), (t_total - t_duration, 0)] #signal is first half
    DAQ_backgroundchannel = [(t_duration, 0), (t_total - t_duration, 1)] #background is second half
    DAQ_clockchannel = [(t_total-t_short, 0), (t_short, 1)] #just need to trigger read!

    channels =  {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel, "DAQ_backgroundchannel_num": DAQ_backgroundchannel, "uWchannel_num": uWchannel}
    return channels, t_total

def makeESRpulsedseq_PDMR(t_laser, t_readoutDelay, t_pi, t_readout):

    t_total = t_laser + uWtolaser_delay + t_pi

    laserchannel = [(t_laser, 1), (t_total - t_laser, 0)]
    uWchannel = [(t_laser + uWtolaser_delay, 0), (t_pi, 1)]
    DAQ_signalchannel = [(t_readoutDelay, 0), (t_readout, 1), (t_total - t_readoutDelay - t_readout, 0)]
    DAQ_backgroundchannel = [(t_laser - t_readoutDelay - t_readout, 0), (t_readout, 1), (t_total - (t_laser - t_readoutDelay - t_readout)- t_readout, 0)]
    DAQ_clockchannel = [(t_total - t_short, 0), (t_short, 1)]  #photocurrent - trigger read from lock in

    channels =  {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel, "DAQ_backgroundchannel_num": DAQ_backgroundchannel, "uWchannel_num": uWchannel}
    return channels, t_total

def makeRabiSeq_PDMR(t_uW, t_laser, t_readoutDelay, t_readout, endPulseDuration): #for PDMR with DAQ reader
    #For working with PDMR, we want all sequences to take the same amount of time since we will be using a lock in amplifier!
    #Here we just have extra time at the end of the each repetition since the delays we care about are pretty short
    t_total = endPulseDuration + uWtolaser_delay + t_laser #total sequence time - now a constant for PDMR!

    laserchannel = [(t_laser, 1), (t_total - t_laser, 0)]
    uWchannel = [(uWtolaser_delay + t_laser, 0), (t_uW, 1), (t_total - uWtolaser_delay - t_laser, 0)]
    DAQ_signalchannel = [(t_readoutDelay, 0), (t_readout, 1), (t_total - t_readoutDelay - t_readout, 0)]
    DAQ_backgroundchannel = [(t_laser - t_readoutDelay - t_readout, 0), (t_readout, 1), (t_total - (t_laser - t_readoutDelay - t_readout)- t_readout, 0)]
    DAQ_clockchannel = [(t_total - t_short, 0), (t_short, 1)]  #photocurrent - trigger read from lock in

    channels =  {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel, "DAQ_backgroundchannel_num": DAQ_backgroundchannel, "uWchannel_num": uWchannel}
    return channels, t_total

def makeRamseySeq_PDMR(t_delay, t_laser, t_readoutDelay, t_piby2, t_readout, endTau): #for PDMR with DAQ reader; no phase cycling!
    #For working with PDMR, we want all sequences to take the same amount of time since we will be using a lock in amplifier!
    #To add a padding time, we put a space in the middle of the laser pulse

    t_laser = 2*round(t_laser/2) #make sure t_laser is divisible by 2! this is because we are going to split us the laser pulse to put deadtime to keep the pulse duration the same length
    t_delay_real = t_delay - t_piby2 #with finite pulses define the delay to be the time from the middle of the two pi/2 pulses
    t_pad = endTau - t_delay #amount of deadtime in the middle of the laser
    t_total = t_laser + t_pad + uWtolaser_delay + 2*t_piby2 + t_delay_real

    laserchannel = [(t_laser/2, 1), (t_pad, 0), (t_laser/2, 1), (t_total-t_laser-t_pad, 0)]
    uWchannel = [(t_laser + t_pad + uWtolaser_delay, 0), (t_piby2, 1), (t_delay_real, 0), (t_piby2, 1), (t_total - (t_laser + t_pad + uWtolaser_delay + 2*t_piby2 + t_delay_real), 0)]
    DAQ_signalchannel = [(t_readoutDelay, 0), (t_readout, 1), (t_total - t_readoutDelay - t_readout, 0)]
    DAQ_backgroundchannel = [(t_laser + t_pad - t_readout - t_readoutDelay, 0), (t_readout, 1), (t_total - (t_laser+t_pad-t_readout) + t_readoutDelay, 0)]

    # DAQ_backgroundchannel = [(t_laser + t_pad - t_readout, 0), (t_readout, 1), (t_total - (t_laser + t_pad - t_readout), 0)]
    DAQ_clockchannel = [(t_total - t_short, 0), (t_short, 1)]  #photocurrent - trigger read from lock in

    channels =  {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel, "DAQ_backgroundchannel_num": DAQ_backgroundchannel, "uWchannel_num": uWchannel}
    return channels, t_total

def makeRamseySeq_PDMR_alt(t_delay, t_laser, t_readoutDelay, t_piby2, t_readout, endTau): #for PDMR with DAQ reader; no phase cycling!
    #For working with PDMR, we want all sequences to take the same amount of time since we will be using a lock in amplifier!
    #To add a padding time, we put a space in the middle of the laser pulse

    t_laser = 2*round(t_laser/2) #make sure t_laser is divisible by 2! this is because we are going to split us the laser pulse to put deadtime to keep the pulse duration the same length
    t_delay_real = t_delay - t_piby2 #with finite pulses define the delay to be the time from the middle of the two pi/2 pulses
    t_pad = endTau - t_delay #amount of deadtime in the middle of the laser
    t_total = t_laser + uWtolaser_delay + 2*t_piby2 + t_delay_real

    laserchannel = [(t_laser, 1), (t_total-t_laser, 0)]
    uWchannel = [(t_laser +  uWtolaser_delay, 0), (t_piby2, 1), (t_delay_real, 0), (t_piby2, 1), (t_total - (t_laser  + uWtolaser_delay + 2*t_piby2 + t_delay_real), 0)]
    DAQ_signalchannel = [(t_readoutDelay, 0), (t_readout, 1), (t_total - t_readoutDelay - t_readout, 0)]
    DAQ_backgroundchannel = [(t_laser - t_readout - t_readoutDelay, 0), (t_readout, 1), (t_total - (t_laser-t_readout) + t_readoutDelay, 0)]

    # DAQ_backgroundchannel = [(t_laser + t_pad - t_readout, 0), (t_readout, 1), (t_total - (t_laser + t_pad - t_readout), 0)]
    DAQ_clockchannel = [(t_total - t_short, 0), (t_short, 1)]  #photocurrent - trigger read from lock in

    channels =  {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel, "DAQ_backgroundchannel_num": DAQ_backgroundchannel, "uWchannel_num": uWchannel}
    return channels, t_total

def makeT2Seq_PDMR(t_delay, t_laser, t_readoutDelay, t_piby2, t_pi, t_readout, endTau): #for PDMR with DAQ reader; no phase cycling
    #For working with PDMR, we want all sequences to take the same amount of time since we will be using a lock in amplifier!
    #To add a padding time, we put a space in the middle of the laser pulse

    t_laser = 2*round(t_laser/2) #make sure t_laser is divisble by 2! this is because we are going to split us the laser pulse to put deadtime to keep the pulse duration the same length
    t_delay_real =  t_delay - round(t_piby2/2) - round(t_pi/2) #to account for the finite uW pulse durations, define the delay to be the time between the center of the pi/2 and pi pulses...
    t_pad = 2*(endTau - t_delay) #this is the amount of padding in the middle of the laser pulse such that all sequences are the same duration - the factor of two comes from the fact we have two delays in the Hahn echo...
    t_total = t_laser + t_pad + uWtolaser_delay + t_piby2 + 2*t_delay


    laserchannel = [(t_laser/2, 1), (t_pad, 0), (t_laser/2, 1), (t_total-t_laser-t_pad, 0)]
    uWchannel = [(t_laser + uWtolaser_delay + t_pad, 0), (t_piby2, 1), (t_delay_real, 0), (t_pi, 1), (t_delay_real, 0), (t_piby2, 1)]
    DAQ_signalchannel = [(t_readoutDelay, 0), (t_readout, 1), (t_total - t_readoutDelay - t_readout, 0)]
    DAQ_backgroundchannel = [(t_laser + t_pad - t_readout, 0), (t_readout, 1), (t_total - (t_laser+t_pad-t_readout), 0)]
    DAQ_clockchannel = [(t_total - t_short, 0), (t_short, 1)]  #photocurrent - trigger read from lock in

    channels =  {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel, "DAQ_backgroundchannel_num": DAQ_backgroundchannel, "uWchannel_num": uWchannel}
    return channels, t_total

def makeT1Seq_PDMR(t_delay, t_laser, t_readoutDelay, t_pi, t_readout, endTau):
    #For working with PDMR, we want all sequences to take the same amount of time since we will be using a lock in amplifier!
    #To add a padding time, we put a space in the middle of the laser pulse

    t_pad = endTau - t_delay #this is the padding time - only one delay in T1 :)
    t_total = t_laser + uWtolaser_delay + t_pi + endTau  #total sequence time - now a constant for PDMR since using a lockin!

    laserchannel = [(t_laser/2, 1), (t_pad, 0), (t_laser/2, 1), (t_total-t_laser-t_pad, 0)]
    uWchannel = [(t_laser + t_pad + uWtolaser_delay, 0), (t_pi, 1), (t_total - t_laser - t_pad - uWtolaser_delay - t_pi, 0)]
    DAQ_signalchannel = [(t_readoutDelay, 0), (t_readout, 1), (t_total - t_readoutDelay - t_readout, 0)]
    DAQ_backgroundchannel = [(t_laser + t_pad - t_readout, 0), (t_readout, 1), (t_total - (t_laser+t_pad-t_readout), 0)]
    DAQ_clockchannel = [(t_total - t_short, 0), (t_short, 1)]  #photocurrent - trigger read from lock in

    channels =  {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel, "DAQ_backgroundchannel_num": DAQ_backgroundchannel, "uWchannel_num": uWchannel}
    return channels, t_total

def makeReadoutDelaySweep_PDMR(t_readoutDelay, t_laser, t_delaymax):
    t_total = t_laser
    laserchannel = [(t_laser, 1)]
    DAQ_signalchannel = [(t_readoutDelay, 0), (t_short, 1), (t_total-t_readoutDelay-t_short, 0)]
    DAQ_clockchannel = [(t_laser - t_short, 0), (t_short, 1)]

    #create a dictonary
    channels = {"laserchannel_num": laserchannel, "DAQ_clockchannel_num": DAQ_clockchannel, "DAQ_signalchannel_num": DAQ_signalchannel}
    return channels, t_total

def makeSequence(sequence, args):
    if sequence == 'ESRseq':
        return makeESRseq_PDMR(*args)
    elif sequence == 'ESRpulsedseq':
        return makeESRpulsedseq_PDMR(*args)
    elif sequence == 'RabiSeq':
        return makeRabiSeq_PDMR(*args)
    elif sequence == 'T1seq':
        return makeT1Seq_PDMR(*args)
    elif sequence == 'T2seq':
        return makeT2Seq_PDMR(*args)
    elif sequence == 'optimReadoutSeq':
        return makeReadoutDelaySweep_PDMR(*args)
    elif sequence == 'Ramseyseq':
        return makeRamseySeq_PDMR(*args)
    elif sequence == 'PLscanSeq':
        return makePLscan_PDMR(*args)
    else:
        print('Error: requested sequence not recognised.')
        sys.exit



#use below to check sequence :)
# channels, duration = makeRamseySeq_PDMR(3000, 3000, 90, 50, 500, 3000)

# for key, value in channels.items():
# 	print(eval(key), value)

# 	total_time_per_channel = 0
# 	for x in value:
# 		total_time_per_channel += x[0]
# 	print("channel", eval(key), "time: ", total_time_per_channel)

# print(duration)

# ps = PulseStreamer('pulsestreamer')

# for channel, pattern in channels.items():
# 	channel = int(eval(channel))
# 	sequence = ps.createSequence()
# 	sequence.setDigital(channel=channel, channel_sequence=pattern)
# 	sequence.plot()

# print(duration)