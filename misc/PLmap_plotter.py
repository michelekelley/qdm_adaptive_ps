import matplotlib.pyplot as plt
import numpy as np



file = "M:\Michele Kelley\GaN\grid_2025-05-02_12h59m40s.txt"
x_set, y_set, x_act, y_act, cts   = np.loadtxt(file, unpack=True)


#Scan parameters
xStepSize = 0.450 #in um --- Resolution limit is 450nm (Rayleigh criterion for laser and objective)
yStepSize = 0.450 #

xFOV = 104  #enter in um (max 104 um)
yFOV = 104 #enter in um (max 104 um)

dx = 5.2

dx_scale =1# 0.9442
dy_scale =1# 0.6558
###########################################################
# END OF USER INPUT #
###########################################################

#Quick error checking...

xFOVmax = 104 #max FOV is 104 um - make sure we do not ask it to do more than it can...
yFOVmax = 104

if xFOVmax < xFOV or yFOVmax < yFOV:
    print('image size requested was too big - reducing to 104 um')

xFOV = min(xFOV, xFOVmax)
yFOV = min(yFOV, yFOVmax)

xStepSizemin = 0.45
yStepSizemin = 0.45

if xStepSize < xStepSizemin or yStepSize < yStepSizemin:
    print('step size requested was too small - increasing to 450 nm')

xSteps = round(xFOV/xStepSize)
ySteps = round(yFOV/yStepSize)

x_scan = np.linspace((-xFOV/2)/dx, (xFOV/2)/dx, xSteps, endpoint=True) #the voltages sent to FSM x input
y_scan = np.linspace((-yFOV/2)/dx, (yFOV/2)/dx, ySteps, endpoint=True) #the voltages sent to FSM y input


X, Y = np.meshgrid(x_scan*dx*dx_scale,y_scan*dx*dy_scale)
dataPL = np.reshape(cts, (xSteps, ySteps))


for i_x in range(xSteps):
    if i_x % 2 != 0:
        dataPL[i_x, :] = np.flip(dataPL[i_x, :])  # need to flip every other line for plotting...
        i_x +=1

fig, ax = plt.subplots()
CS = ax.pcolormesh(X,Y, dataPL, cmap = plt.colormaps['inferno'], vmax = 30000)
fig.colorbar(CS, ax=ax, label = 'counts (cts/s)')

# setting labels
plt.xlabel("x (um)")
plt.ylabel("y (um)")


plt.show()