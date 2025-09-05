from optbayesexpt.obe_base import OptBayesExpt

import numpy as np


class OptBayesExptNuisanceParameter(OptBayesExpt):
    """OptBayesExpt adding measurement uncertainty as an unknown parameter.

    OptBayesExptNoiseParameter is designed for cases where the experimental
    uncertainty / standard deviation of the measurement noise is an unknown.
    The standard deviation of the measurement
    noise is included as one of the parameters.
    The methods rely on several assumptions:

        - The noise in measurement data is well-described by additive,
          normally-distributed (Gaussian) noise.
        - The noise is independent of settings and other parameters.

    Arguments:
        measurement_model (function): A function accepting (settings,
            parameters, constants) arguments and returning model values of
            experiment outputs. See the ``model_function`` arg of
            ``OptBayesExpt``.
        setting_values (tuple of arrays): Arrays of allowed values for each
            setting.  See the ``setting_values`` arg of ``OptBayesExpt``.
        parameter_samples (tuple of arrays): random draws of each model
            parameter representing the prior probability distribution.
            See the ``parameter_samples`` arg of ``OptBayesExpt``. One of the
            parameter_sample arrays must be the standard deviation of the
            measurement noise, idendified by the ``noise_parameter_index`` arg.
        constants (tuple): settings or parameters that are assumed constant.
            See the ``constants`` arg of ``OptBayesExpt``.
        nuisance_parameter_index (int or tuple): identifies which of the arrays
            in the ``paramter_samples`` input are nuisance parameters, meaning parameters that
            are necessary to accurately model experiment output, but whose values are not
            important. Parameters describing a background signal might be nuisance parameters,
            for example.

        \*\*kwargs: Keyword arguments passed to the parent classes.

    **Attributes:**
    """

    def __init__(self, measurement_model, setting_values, parameter_samples,
                 constants, nuisance_parameter_index=None, **kwargs):
        OptBayesExpt.__init__(self, measurement_model, setting_values,
                              parameter_samples, constants, **kwargs)

        # identify the measurement noise parameter.
        #: int: Stores the nuisance_parameter_index argument
        if nuisance_parameter_index is not None:
            self.nuisance_parameter_index = np.atleast_1d(nuisance_parameter_index)
            self.utility = self.utility_nuisance_param
            paramix = np.arange(self.n_dims, dtype=int)
            if len(nuisance_parameter_index) > 0:
                mask = np.ones(self.n_dims, dtype=bool)
                mask[self.nuisance_parameter_index] = False
                self.goal_parameter_index = paramix[mask]
            else:
                self.goal_parameter_index = paramix

        self.chunk_size = 0.1   # fraction of particles to include in slice
        self.slice_frac = np.power(self.chunk_size, 1.0 / len(self.goal_parameter_index))
        self.just_resampled = True
        self.slice_ix = np.arange(self.n_particles, dtype=int)

    def yvar_from_nuisance_draws(self):
        """Models the measurement variance solely due to parameter
        distributions.

        Evaluates the effect of the distribution
        of parameter values on the distribution of model outputs for every
        setting combination. This calculation is done as part of the
        *utility* calculation as an approximation to the information
        entropy. For each of ``self.N_DRAWS`` samples from the parameter
        distribution, this method models a noise-free experimental output
        for all setting combinations and returns the variance of the model
        values for each setting combination.

        Returns:
            :obj:`ndarray` with shape of :code:`self.setting_indices`
        """

        # whole-distribution variance
        paramsets = self.randdraw(self.N_DRAWS)
        # fill the model results for each drawn parameter set
        for i, oneparamset in enumerate(paramsets.T):
            self.utility_y_space[i] = self.eval_over_all_settings(oneparamset)
        # calculate the variance of results for each setting
        yvar_all = np.var(self.utility_y_space, axis=0)

        # Const-theta variance
        # take a hyper-slice out of the particle distribution near the goal parameter means


        if self.just_resampled is True:
            # select slices -- argsort method
            # slice_ix = self._particle_indices
            # middle = int(self.n_particles / 2)
            # for goal in self.goal_parameter_index:
            #     sorted_ix = np.argsort(self.particles[goal])
            #     middle = int(len(sorted_ix) / 2)
            #     half_slice = int(slice_frac * middle)
            #     self.slice_ix = sorted_ix[middle - half_slice : middle + half_slice]

            # select slices -- mean, std method
            mask = np.ones(self.n_particles, dtype=bool)
            for goal in self.goal_parameter_index:
                mean = np.mean(self.parameters[goal])
                std = np.std(self.parameters[goal])
                mask &= (self.parameters[goal] > mean - self.slice_frac * std)
                mask &= (self.parameters[goal] < mean + self.slice_frac * std)
            self.slice_ix, = np.nonzero(mask)

        # now select N_DRAWS from the slice
        slice_wts = self.particle_weights[self.slice_ix] / \
                    np.sum(self.particle_weights[self.slice_ix])

        drawn_indices = self.rng.choice(self.slice_ix, size=self.N_DRAWS, p=slice_wts)

        paramsets = self.particles[:, drawn_indices]
        # fill the model results for each drawn parameter set, only nuisance params varying
        for i, oneparamset in enumerate(paramsets.T):
            self.utility_y_space[i] = self.eval_over_all_settings(oneparamset)
        # calculate the variance of results for each setting

        yvar_nui = np.var(self.utility_y_space, axis=0)
        return yvar_all, yvar_nui

    def utility_nuisance_param(self):
        """ Estimate the utility as a function of settings.

        The *utility* is the predicted benefit/cost ratio of a new
        measurement where the benefit is given in terms of a change in the
        information entropy of the parameter distribution. This algorithm
        corresponds to the "variance algorithm" of [#f1]_.

        In this algorithm, we use the logarithm of variance as an
        approximation for the information entropy.  The variance of model
        outputs produced by :code:`N_DRAWS` samples of the parameter
        distribution and the variance of the measurement noise are calculated
        separately.

        Execution of ``utility_variance`` is faster than ``utility_variance``
        and ``utility_pseudo`` and the decision quality is very similar to
        ``utility_KLD``.

        Returns:
            Approximate utility as an :obj:`ndarray` with dimensions of
            :code:`self.setting_indices`.
        """
        var_param, var_pest = self.yvar_from_nuisance_draws()
        var_n = self.yvar_noise_model()
        cost = self.cost_estimate()
        utility_v = np.sum(np.log((var_param + var_n) / (var_pest + var_n)), axis=0)
        # print(utility_v)
        # summed over output channels
        return utility_v / cost