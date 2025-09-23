import nidaqmx
from nidaqmx.constants import *
from connectionConfig import *
import sys
from misc.reader_class import Reader


class Reader_DAQ(Reader):

    def __init__(self, sample_rate, n_samples, PDMR_channel=DAQ_PDMR_read, sample_clock=DAQ_SampleClk,
                 trigger_channel=DAQ_StartTrig, counter_signal = DAQ_CounterSignal, counter_background = DAQ_CounterBackground, DAQ_SignalChannel = DAQ_Signal, DAQ_BackgroundChannel = DAQ_Background):
        super().__init__()
        self.PDMR_channel = PDMR_channel
        self.sample_clock = sample_clock
        self.trigger_channel = trigger_channel
        self.n_samples = 0
        self.timeout = 100  #10 s
        
        try:
            #task for reading the voltage from the lockin
            self.readTask_Lockin = nidaqmx.Task() 
            self.readTask_Lockin.ai_channels.add_ai_voltage_chan(self.PDMR_channel) # Add a voltage channel that reads the DAQ_PDMR defined in connectionConfig
            self.readTask_Lockin.timing.cfg_samp_clk_timing(rate=sample_rate, source=sample_clock, active_edge=Edge.RISING,sample_mode=AcquisitionType.FINITE, samps_per_chan=n_samples) #set sampling using external source, the rate=sample_rate just tells the DAQ what to expect to properly allocate buffering!
            # self.readTask_Lockin.triggers.start_trigger.cfg_dig_edge_start_trig(trigger_channel, trigger_edge=Edge.RISING) #set acquisiton trigger

            #task for the two counter channels from the SPC/MW switches
            self.readTask_SignalCounter = nidaqmx.Task()
            self.readTask_BackgroundCounter = nidaqmx.Task()

            signalcounter = self.readTask_SignalCounter.ci_channels.add_ci_count_edges_chan(counter_signal, initial_count = 0, count_direction=CountDirection.COUNT_UP) #create counter for signal
            backgroundcounter = self.readTask_BackgroundCounter.ci_channels.add_ci_count_edges_chan(counter_background, initial_count = 0, count_direction=CountDirection.COUNT_UP) #create counter for background
            signalcounter.ci_count_edges_term = DAQ_SignalChannel #set the port for the signal counter (see connectionConfig)
            backgroundcounter.ci_count_edges_term = DAQ_BackgroundChannel #set the port for the background counter (see connectionConfig)

            # signalcounter.ci_count_edges_thresh_voltage = 2  #N/A for this DAQ :(
            # backgroundcounter.ci_count_edges_thresh_voltage = 2

            self.readTask_SignalCounter.timing.cfg_samp_clk_timing(rate=sample_rate, source=sample_clock, active_edge=Edge.FALLING, sample_mode=AcquisitionType.FINITE, samps_per_chan=n_samples) #set sampling using external source, the rate=sample_rate just tells the DAQ what to expect to properly allocate buffering!
            self.readTask_BackgroundCounter.timing.cfg_samp_clk_timing(rate=sample_rate, source=sample_clock,active_edge=Edge.FALLING,sample_mode=AcquisitionType.FINITE,samps_per_chan=n_samples)
            # self.readTask_Counter.triggers.start_trigger.cfg_dig_edge_start_trig(trigger_channel, trigger_edge=Edge.RISING) #set acquisiton trigger ---MAY NEED THIS TO TRIGGER BOTH AT THE SAME TIME???

        except Exception as excpt:
            print('Error configuring DAQ. Please check your DAQ is connected and powered. Exception details:', type(excpt).__name__, '.', excpt)
            self.readTask_SignalCounter.close()
            self.readTask_BackgroundCounter.close()
            self.readTask_Lockin.close()
            sys.exit()


    def read(self, n_samples):
        try:
            #start the tasks --- think need to start counter task first??
            self.readTask_SignalCounter.start()
            self.readTask_BackgroundCounter.start()
            self.readTask_Lockin.start()

            lockin_data = self.readTask_Lockin.read(number_of_samples_per_channel=n_samples)
            signalcounter_data = self.readTask_SignalCounter.read(number_of_samples_per_channel=n_samples)
            backgroundcounter_data = self.readTask_BackgroundCounter.read(number_of_samples_per_channel=n_samples)

            self.readTask_SignalCounter.stop()
            self.readTask_BackgroundCounter.stop()
            self.readTask_Lockin.stop()

            lockin_result = lockin_data[-1] #just take final element  
            counter_signal_result = signalcounter_data[-1] #-signalcounter_data[0]
            counter_background_result = backgroundcounter_data[-1] #- backgroundcounter_data[0]

            return lockin_result, counter_signal_result, counter_background_result
        
        except Exception as excpt:
            print('Error: could not read DAQ. Please check your DAQ\'s connections. Exception details:', type(excpt).__name__, '.', excpt)
            sys.exit()
        
        
    def close(self):
        self.readTask_SignalCounter.close()
        self.readTask_BackgroundCounter.close()
        self.readTask_Lockin.close()
   

    # def setup(self, n_samples, timeout):
    #     self.n_samples = n_samples
    #     self.timeout = timeout
    #     n_samples_per_daq_read = n_samples 
    #     # Configure external sample clock from the sample_clock input, expecting
    #     # a max clock rate DAQ_MaxSamplingRate and NsampsPerDAQread readings
    #     self.readTask_Lockin.timing.cfg_samp_clk_timing(DAQ_MaxSamplingRate, self.sample_clock, Edge.RISING, AcquisitionType.FINITE, n_samples_per_daq_read)
