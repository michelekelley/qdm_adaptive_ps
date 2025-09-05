import TimeTagger as TT



def setup():

    TT.setTimeTaggerChannelNumberScheme(2) #have older version of timetagger that has differ channel scheme. calling this supresses warning.
    tagger = TT.createTimeTagger()
    tagger.setStreamBlockSize(max_events=131072, max_latency=3) #really short readtimes so reduce max_latency...
    return tagger

def read(tagger, timetoread):

    counter = TT.Countrate(tagger, [1])

    # counter.start()
    counter.startFor(timetoread*1e12) #automatically clears the measurement -- in ps
    counter.waitUntilFinished()

    data = counter.getData()
    return data[0] #returns count rates in Hz
