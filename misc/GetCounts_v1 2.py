# for NI PCIe-6323 DAQ
# by Brendan McCullian

# Use this program to read counts from the single photon counter over some duration.
# The program works by setting up a counter read and reporting the count rate.
# The count rate is reported in units of counts/second.
# There's 200 ms of latency on this program, presumably from DAQ programming.

# Imports
import matplotlib.pyplot as plt
import numpy as np
import sys
import nidaqmx
from nidaqmx.constants import AcquisitionType, CountDirection, Edge, Level
import time

###########################################################
# START OF USER INPUT #
###########################################################

# LIST OF IN-USE COUNTER TERMINALS
counter_channel_DC = "/Dev1/PFI0"
counter_channel_CLOCK = "/Dev1/PFI1"
counter_channel_SIG = "/Dev1/PFI2"
counter_channel_NORM = "/Dev1/PFI3"

def getcountrate(duration):

    rate = 1/duration

    # Create arrays to hold data
    data_PL_DC = []  # cts/s
    data_PL_SIG = []
    data_PL_NORM = []


    with nidaqmx.Task() as task, nidaqmx.Task() as task_2, nidaqmx.Task() as task_3, nidaqmx.Task() as task_4:

        # setting up counter 0 to be a clock pulse train
        channel = task.co_channels.add_co_pulse_chan_freq(
            "Dev1/ctr0", idle_state=Level.LOW, initial_delay=0.0, freq=rate, duty_cycle=0.5
        )
        channel.co_pulse_term = counter_channel_CLOCK
        task.timing.cfg_implicit_timing(sample_mode=AcquisitionType.CONTINUOUS)
        task.start()

        # setting up counter 1 to read the DC counts
        channel_2 = task_2.ci_channels.add_ci_count_edges_chan(
            "Dev1/ctr1",
            edge=Edge.RISING,
            initial_count=0,
            count_direction=CountDirection.COUNT_UP,
        )
        task_2.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
                                          active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        channel_2.ci_count_edges_term = counter_channel_DC
        task_2.start()

        # setting up counter 2 to read the SIG counts
        channel_3 = task_3.ci_channels.add_ci_count_edges_chan(
            "Dev1/ctr2",
            edge=Edge.RISING,
            initial_count=0,
            count_direction=CountDirection.COUNT_UP,
        )
        task_3.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
                                          active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        channel_3.ci_count_edges_term = counter_channel_SIG
        task_3.start()

        # setting up counter 3 to read the NORM counts
        channel_4 = task_4.ci_channels.add_ci_count_edges_chan(
            "Dev1/ctr3",
            edge=Edge.RISING,
            initial_count=0,
            count_direction=CountDirection.COUNT_UP,
        )
        task_4.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
                                          active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        channel_4.ci_count_edges_term = counter_channel_NORM
        task_4.start()

        try:
            for i in [0]:
                if i == 0:
                    edge_counts_old_DC = 0
                    edge_counts_old_SIG = 0
                    edge_counts_old_NORM = 0
                edge_counts_new_DC = task_2.read(number_of_samples_per_channel=1)
                data_PL_DC.append((edge_counts_new_DC[0] - edge_counts_old_DC) / (duration))
                # data_PL_now_DC = '{:,}'.format((edge_counts_new[0] - edge_counts_old) / (duration))
                edge_counts_new_SIG = task_3.read(number_of_samples_per_channel=1)
                data_PL_SIG.append((edge_counts_new_SIG[0] - edge_counts_old_SIG) / (duration))
                # data_PL_now_DC = '{:,}'.format((edge_counts_new[0] - edge_counts_old) / (duration))
                edge_counts_new_NORM = task_4.read(number_of_samples_per_channel=1)
                data_PL_NORM.append((edge_counts_new_NORM[0] - edge_counts_old_NORM) / (duration))
                # data_PL_now_DC = '{:,}'.format((edge_counts_new[0] - edge_counts_old) / (duration))

                #print(data_PL_DC)
                #print(data_PL_SIG)
                #print(data_PL_NORM)

                edge_counts_old_DC = edge_counts_new_DC[0]
                edge_counts_old_SIG = edge_counts_new_SIG[0]
                edge_counts_old_NORM = edge_counts_new_NORM[0]

        except KeyboardInterrupt:
            #print('pressed')
            task_2.stop()
            task_3.stop()
            task_4.stop()
            task.stop()
            sys.exit()
        finally:
            return [data_PL_DC[0],data_PL_SIG[0],data_PL_NORM[0]]
            # return data_PL_DC[0]




def getcounts_init(duration):

    rate = 1 / duration

    try:
        # with nidaqmx.Task() as task, nidaqmx.Task() as task_2, nidaqmx.Task() as task_3, nidaqmx.Task() as task_4:

        task = nidaqmx.Task()
        task_2 = nidaqmx.Task()
        task_3 = nidaqmx.Task()
        task_4 = nidaqmx.Task()

        # setting up counter 0 to be a clock pulse train
        channel = task.co_channels.add_co_pulse_chan_freq(
            "Dev1/ctr0", idle_state=Level.LOW, initial_delay=0.0, freq=rate, duty_cycle=0.5
        )
        channel.co_pulse_term = counter_channel_CLOCK
        task.timing.cfg_implicit_timing(sample_mode=AcquisitionType.CONTINUOUS)
        # task.start()

        # setting up counter 1 to read the DC counts
        channel_2 = task_2.ci_channels.add_ci_count_edges_chan(
            "Dev1/ctr1",
            edge=Edge.RISING,
            initial_count=0,
            count_direction=CountDirection.COUNT_UP,
        )
        task_2.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
                                          active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        channel_2.ci_count_edges_term = counter_channel_DC
        # task_2.start()

        # setting up counter 2 to read the SIG counts
        channel_3 = task_3.ci_channels.add_ci_count_edges_chan(
            "Dev1/ctr2",
            edge=Edge.RISING,
            initial_count=0,
            count_direction=CountDirection.COUNT_UP,
        )
        task_3.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
                                          active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        channel_3.ci_count_edges_term = counter_channel_SIG
        # task_3.start()

        # setting up counter 3 to read the NORM counts
        channel_4 = task_4.ci_channels.add_ci_count_edges_chan(
            "Dev1/ctr3",
            edge=Edge.RISING,
            initial_count=0,
            count_direction=CountDirection.COUNT_UP,
        )
        task_4.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
                                          active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        channel_4.ci_count_edges_term = counter_channel_NORM
        # task_4.start()

    except Exception as e:
        print(f"Error creating task: {e}")

    return(task, task_2, task_3, task_4)

def getcounts(task, task_2, task_3, task_4):

    # Create arrays to hold data
    data_PL_DC = []  # cts/s
    data_PL_SIG = []
    data_PL_NORM = []

    task = task
    task_2 = task_2
    task_3 = task_3
    task_4 = task_4


    # with nidaqmx.Task() as task, nidaqmx.Task() as task_2, nidaqmx.Task() as task_3, nidaqmx.Task() as task_4:

        # # setting up counter 0 to be a clock pulse train
        # channel = task.co_channels.add_co_pulse_chan_freq(
        #     "Dev1/ctr0", idle_state=Level.LOW, initial_delay=0.0, freq=rate, duty_cycle=0.5
        # )
        # channel.co_pulse_term = counter_channel_CLOCK
        # task.timing.cfg_implicit_timing(sample_mode=AcquisitionType.CONTINUOUS)
    task.start()

        # # setting up counter 1 to read the DC counts
        # channel_2 = task_2.ci_channels.add_ci_count_edges_chan(
        #     "Dev1/ctr1",
        #     edge=Edge.RISING,
        #     initial_count=0,
        #     count_direction=CountDirection.COUNT_UP,
        # )
        # task_2.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
        #                                   active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        # channel_2.ci_count_edges_term = counter_channel_DC
    task_2.start()

        # # setting up counter 2 to read the SIG counts
        # channel_3 = task_3.ci_channels.add_ci_count_edges_chan(
        #     "Dev1/ctr2",
        #     edge=Edge.RISING,
        #     initial_count=0,
        #     count_direction=CountDirection.COUNT_UP,
        # )
        # task_3.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
        #                                   active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        # channel_3.ci_count_edges_term = counter_channel_SIG
    task_3.start()

        # # setting up counter 3 to read the NORM counts
        # channel_4 = task_4.ci_channels.add_ci_count_edges_chan(
        #     "Dev1/ctr3",
        #     edge=Edge.RISING,
        #     initial_count=0,
        #     count_direction=CountDirection.COUNT_UP,
        # )
        # task_4.timing.cfg_samp_clk_timing(rate, source=counter_channel_CLOCK,
        #                                   active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS)
        # channel_4.ci_count_edges_term = counter_channel_NORM
    task_4.start()

    try:

        data_PL_DC.append(task_2.read(number_of_samples_per_channel=1)[0])
        data_PL_SIG.append(task_3.read(number_of_samples_per_channel=1)[0])
        data_PL_NORM.append(task_4.read(number_of_samples_per_channel=1)[0])




            # for i in [0]:
            #     if i == 0:
            #         edge_counts_old_DC = 0
            #         edge_counts_old_SIG = 0
            #         edge_counts_old_NORM = 0
            #     edge_counts_new_DC = task_2.read(number_of_samples_per_channel=1)
            #     data_PL_DC.append(edge_counts_new_DC[0] - edge_counts_old_DC)
            #     # data_PL_now_DC = '{:,}'.format((edge_counts_new[0] - edge_counts_old) / (duration))
            #     edge_counts_new_SIG = task_3.read(number_of_samples_per_channel=1)
            #     data_PL_SIG.append(edge_counts_new_SIG[0] - edge_counts_old_SIG)
            #     # data_PL_now_DC = '{:,}'.format((edge_counts_new[0] - edge_counts_old) / (duration))
            #     edge_counts_new_NORM = task_4.read(number_of_samples_per_channel=1)
            #     data_PL_NORM.append(edge_counts_new_NORM[0] - edge_counts_old_NORM)
            #     # data_PL_now_DC = '{:,}'.format((edge_counts_new[0] - edge_counts_old) / (duration))
            #
            #     #print(data_PL_DC)
            #     #print(data_PL_SIG)
            #     #print(data_PL_NORM)
            #
            #     edge_counts_old_DC = edge_counts_new_DC[0]
            #     edge_counts_old_SIG = edge_counts_new_SIG[0]
            #     edge_counts_old_NORM = edge_counts_new_NORM[0]

        task.stop()
        task_2.stop()
        task_3.stop()
        task_4.stop()


    except KeyboardInterrupt:
        #print('pressed')
        task_2.stop()
        task_3.stop()
        task_4.stop()
        task.stop()
        sys.exit()
    finally:

        return [data_PL_DC[0],data_PL_SIG[0],data_PL_NORM[0]]
        # return data_PL_DC[0]

def getcounts_close(task, task_2, task_3, task_4):

    task = task
    task_2 = task_2
    task_3 = task_3
    task_4 = task_4

    task.close()
    task_2.close()
    task_3.close()
    task_4.close()


###########################################################
# END OF USER INPUT #
###########################################################

# EXAMPLE SYNTAX, ASLO TESTING
# tasks = getcounts_init(1)
# print('here')
# start_time = time.time()
# counts = getcounts(tasks[0], tasks[1], tasks[2], tasks[3])
# end_time = time.time()
# getcounts_close(tasks[0], tasks[1], tasks[2], tasks[3])
# print(counts)
# time_spent = end_time - start_time
# print('Duration = ' + str(time_spent))




# start_time = time.time()
# countrate = getcounts(1)
# end_time = time.time()
#
# time_spent = end_time - start_time
#
#
#
# print(countrate)
# print('Duration = ' + str(time_spent))