import TimeTagger as TT
import time
import numpy as np



def setup():

    TT.setTimeTaggerChannelNumberScheme(2) #have older version of timetagger that has differ channel scheme. calling this supresses warning.
    tagger = TT.createTimeTagger()
    tagger.setStreamBlockSize(max_events=131072, max_latency=2) #really short readtimes so reduce max_latency...
    sync = TT.SynchronizedMeasurements(tagger)

    return sync

def read(sync, n_repeats):

    countsA = TT.CountBetweenMarkers(sync.getTagger(), click_channel=1, begin_channel=2, end_channel=-2, n_values=n_repeats)
    countsB = TT.CountBetweenMarkers(sync.getTagger(), click_channel=1, begin_channel=4, end_channel=-4, n_values=n_repeats)

    sync.clear() #removes old data from buffer
    sync.start() #cues up new measurement for n_repeats (as set in createTT())
    while countsA.ready() == False or countsB.ready() == False:
        time.sleep(0.0005) #continually poll until measurements are done (in s)
    sync.stop() #stop after done...

    dataA = countsA.getData() #read real counts in each bin
    dataB = countsB.getData()

    binsA = countsA.getBinWidths() #get bin widths in ps
    binsB = countsB.getBinWidths()

    rateA = 1e12 * np.sum(dataA) / np.sum(binsA)
    rateB = 1e12 * np.sum(dataB) / np.sum(binsB)

    return rateA, rateB #returns count rates in Hz