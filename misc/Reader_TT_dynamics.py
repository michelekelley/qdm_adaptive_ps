import TimeTagger as TT



def setup():

    TT.setTimeTaggerChannelNumberScheme(2) #have older version of timetagger that has differ channel scheme. calling this supresses warning.
    tagger = TT.createTimeTagger()
    tagger.setStreamBlockSize(max_events=131072, max_latency=2) #really short readtimes so reduce max_latency...

    return tagger

def read(tagger, binwidth, n_bins, avgtime):
    
    histogram = TT.Histogram(tagger.getTagger(), click_channel=1, start_channel=2, binwidth = binwidth , n_bins = n_bins)
    
    histogram.startFor(avgtime*1e9) #automatically clears the measurement -- in ps
    histogram.waitUntilFinished()

    bins = histogram.getIndex()
    counts = histogram.getData()
    
    return counts, bins #returns index and data of size n_bins