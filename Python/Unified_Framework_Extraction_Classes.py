# Code based on Matei's Event class in the ShipSoft framework
# booklet. Adjusted for the Mainz ECAL use case.

import ROOT
ROOT.gROOT.SetBatch(True) 
import os
import types
import sys
import numpy as np
import csv
from iminuit import Minuit
from scipy.optimize import curve_fit
import re
import glob



class SimFileReader:
    """
    This class opens and reads a ShipSoft simulation ROOT file.
    """

    def __init__(self, path, ntuple="events"):
        """
        Here we open a simulation file.
        """
    
        self.path = path
        self._reader = ROOT.RNTupleReader.Open(ntuple, path)
        self._views = {}
        self._closed = False
        
    @property
    def reader(self):
        if self._reader is None:
            raise RuntimeError(f"reader for {self.path!r} is closed")
        return self._reader
    
    def view(self, field, cpp_type, optional=False):
            """Create a view on `field`; with optional=True return None if absent."""
            try:
                v = self.reader.GetView[cpp_type](field)
            except Exception:
                if optional:
                    return None
                raise
            self._views[field] = v
            return v
    

    def Diagnostic_Plotting(self, input_file: str, plotting_directory: str):
        """
        This method is for users to test if their simulations ran correctly.
        Currently, we plot: the full energy histogram; the first and last layer
        energy histogram; the full x-y hit distribution; the first and last layer
        hit distribution; and the energy-based acceptance.
        """

        print(f"Beginning diagnostics on: {input_file}")
        print(".............................................")

        # Collecting all of the data

        #super().__init__(input_file)
        self.plotting_directory = plotting_directory
        
        self.view("sim_hits", "std::vector<SHiP::SimHit>")
        self.view("sim_particles", "std::vector<SHiP::SimParticle>")
        
        self.x_positions = []
        self.y_positions = []
        self.z_positions = []
        
        self.edeps = []
        self.init_momenta_x = []
        self.init_momenta_y = []
        self.init_momenta_z = []

        self.geometry_node_ids = []
        self.detector_ids = []
        
        for i in self.entries():
            hits = self["sim_hits"](i)
            sim_particle = self["sim_particles"](i)

            for sp in sim_particle:
                if sp.pdg_code == 13:
                    self.init_momenta_x.append(sp.momentum[0])
                    self.init_momenta_y.append(sp.momentum[1])
                    self.init_momenta_z.append(sp.momentum[2])
                
            for h in hits:
                if h.position[2] < 500:
                    self.x_positions.append(float(h.position[0]))
                    self.y_positions.append(float(h.position[1]))
                    self.z_positions.append(float(h.position[2]))
                    
                    self.edeps.append(h.energy_deposit)
                    
                    self.geometry_node_ids.append(h.geometry_node_id)
                    self.detector_ids.append(h.detector_id)


            del hits
            del sim_particle

        self.x_positions = np.ascontiguousarray(np.asarray(self.x_positions, dtype=np.float64))
        self.y_positions = np.ascontiguousarray(np.asarray(self.y_positions, dtype=np.float64))
        self.z_positions = np.ascontiguousarray(np.asarray(self.z_positions, dtype=np.float64))
    
        self.edeps = np.ascontiguousarray(np.asarray(self.edeps, dtype=np.float64))
        
        self.init_momenta_x = np.ascontiguousarray(np.asarray(self.init_momenta_x, dtype=np.float64))
        self.init_momenta_y = np.ascontiguousarray(np.asarray(self.init_momenta_y, dtype=np.float64))
        self.init_momenta_z = np.ascontiguousarray(np.asarray(self.init_momenta_z, dtype=np.float64))

        self.geometry_node_ids = np.ascontiguousarray(np.asarray(self.geometry_node_ids, dtype=np.float64))
        self.detector_ids = np.ascontiguousarray(np.asarray(self.detector_ids, dtype=np.float64))

        # Plot the SimParticle momentum xy distribution
        canvas = ROOT.TCanvas("c_sim_particle_pxy", "sim_particle_pxy", 900, 700)
        canvas.SetLeftMargin(0.15)

        hist = ROOT.TH2D("momentum_xy", "momentum_xy", 
                      100, np.min(self.init_momenta_x), np.max(self.init_momenta_x),
                      100, np.min(self.init_momenta_y), np.max(self.init_momenta_y))

        for xv, yv in zip(self.init_momenta_x, self.init_momenta_y):
            hist.Fill(xv, yv)

        hist.GetXaxis().SetTitle(r"p_{x} [GeV]")
        hist.GetYaxis().SetTitle(r"p_{y} [GeV]")
        hist.Draw()

        canvas.SaveAs(os.path.join(self.plotting_directory, "sim_particle_pxy.png"))

        # Plot the SimParticle momentum xz distribution
        canvas = ROOT.TCanvas("c_sim_particle_pxz", "sim_particle_pxz", 900, 700)
        canvas.SetLeftMargin(0.15)

        hist = ROOT.TH2D("momentum_xz", "momentum_xz", 
                      100, np.min(self.init_momenta_z), np.max(self.init_momenta_z),
                      100, np.min(self.init_momenta_x), np.max(self.init_momenta_x))
        
        for xv, yv in zip(self.init_momenta_z, self.init_momenta_x):
            hist.Fill(xv, yv)
        
        hist.GetXaxis().SetTitle(r"p_{z} [GeV]")
        hist.GetYaxis().SetTitle(r"p_{x} [GeV]")
        hist.Draw()
        canvas.SaveAs(os.path.join(self.plotting_directory, "sim_particle_pxz.png"))

        # Plot the SimParticle momentum yz distribution
        canvas = ROOT.TCanvas("c_sim_particle_pyz", "sim_particle_pyz", 900, 700)
        canvas.SetLeftMargin(0.15)
        hist = ROOT.TH2D("momentum_yz", "momentum_yz", 
                      100, np.min(self.init_momenta_z), np.max(self.init_momenta_z),
                      100, np.min(self.init_momenta_y), np.max(self.init_momenta_y))

        for xv, yv in zip(self.init_momenta_z, self.init_momenta_y):
            hist.Fill(xv, yv)

        hist.GetXaxis().SetTitle(r"p_{z} [GeV]")
        hist.GetYaxis().SetTitle(r"p_{y} [GeV]")
        hist.Draw()
        canvas.SaveAs(os.path.join(self.plotting_directory, "sim_particle_pyz.png"))


        # Plot the x-z, y-z and y-x hits
        def make_hits(self, n_bins=100):
            """Return the three hit projections: xz, yz, yx."""
            # (name, x-array, y-array, xlabel, ylabel)
            projections = [
                ("xz_hits", self.z_positions, self.x_positions, "z [mm]", "x [mm]"),
                ("yz_hits", self.z_positions, self.y_positions, "z [mm]", "y [mm]"),
                ("yx_hits", self.y_positions, self.x_positions, "y [mm]", "x [mm]"),
            ]

            hists = {}
            for name, xs, ys, xlab, ylab in projections:
                xs = np.asarray(xs, dtype=float)
                ys = np.asarray(ys, dtype=float)
                if xs.size == 0:
                    continue

                h = ROOT.TH2D(
                    name, f"{name};{xlab};{ylab}",
                    n_bins, xs.min(), xs.max(),
                    n_bins, ys.min(), ys.max(),
                )
                h.SetDirectory(0)          # survives the function scope
                h.Sumw2()

                for xv, yv in zip(xs, ys):
                    h.Fill(xv, yv)

                hists[name] = h

            return hists
            
        hists = make_hits(self)
        canvas = ROOT.TCanvas("c_hits", "hit projections", 900, 700)
        canvas.SetLeftMargin(0.15)
        canvas.Divide(2, 2)

        for i, (name, h) in enumerate(hists.items(), start=1):
            canvas.cd(i)
            h.Draw("COLZ")
            ROOT.gPad.SetLogz()        # usually needed for sparse hit maps
            ROOT.gPad.SetGrid()

        canvas.cd(4)
        canvas.SaveAs(os.path.join(self.plotting_directory, "hits_xz_yz_yx.png"))

        # Plot the detector_id - z position
        canvas = ROOT.TCanvas("c_detector_id", "detector_id", 900, 700)
        canvas.SetLeftMargin(0.15)

        hist = ROOT.TH2D("detector_id_z", "detector_id_z", 
                      100, np.min(self.z_positions), np.max(self.z_positions),
                      100, np.min(self.detector_ids), np.max(self.detector_ids))

        for xv, yv in zip(self.z_positions, self.detector_ids):
            hist.Fill(xv, yv)

        hist.GetXaxis().SetTitle("z [mm]")
        hist.GetYaxis().SetTitle("Detector Id")
        hist.Draw()

        canvas.SaveAs(os.path.join(self.plotting_directory, "detector_id_z.png"))


        # Plot the geometry_node_id - z position
        canvas = ROOT.TCanvas("c_geometry_id", "geometry_id", 900, 700)
        canvas.SetLeftMargin(0.15)
        
        hist = ROOT.TH2D("geometry_id_z", "geometry_id_z", 
                      100, np.min(self.z_positions), np.max(self.z_positions),
                      100, np.min(self.geometry_node_ids), np.max(self.geometry_node_ids))
        
        for xv, yv in zip(self.z_positions, self.geometry_node_ids):
            hist.Fill(xv, yv)
        
        hist.GetXaxis().SetTitle("z [mm]")
        hist.GetYaxis().SetTitle("Geometry Id")
        hist.Draw()
        
        canvas.SaveAs(os.path.join(self.plotting_directory, "geometry_id_z.png"))


    def __getitem__(self, field):
        return self._views[field]
    
    def __len__(self):
        return int(self.reader.GetNEntries())
    
    def entries(self, limit=None):
        n = len(self)
        return range(n if limit is None else min(n, limit))
    
    def close(self):
        if self._closed:
            return
        self._closed = True
        self._views.clear()
        self._reader = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

class MIP_Calibration(SimFileReader):
    """
    This class is dedicated to doing a minimum ionising particle
    (MIP) calibration.
    """
    
    def __init__(self, input_file: str, plotting_directory: str):
        """
        Here, we open the simulation file and extract the
        thin and wide layer energy depositions for later use
        """

        super().__init__(input_file)  # sets the reader, views, and alive
        self.plotting_directory = plotting_directory

        self.view("sim_hits", "std::vector<SHiP::SimHit>")

        self.z_positions = []
        self.edeps = []

        for i in self.entries():
            hits = self["sim_hits"](i)

            for h in hits:
                z = float(h.position[2])
                self.z_positions.append(z)

                if z < 500:
                    self.edeps.append(float(h.energy_deposit))

            del hits

        self.edeps = 1000*np.array(self.edeps) # Conversion from GeV -> MeV
        #self.edeps = self.edeps[self.edeps > 0.5] # Removal of low-energy hits

    def langaus_value(self, x: list, mpv: float, landau_sigma: float, gauss_sigma: float):
        """
        This method performs the Landau-Gaussian convolution.
        
        Parameters:
            x (array-like): x values.
            mpv (array-like): most-probable value, the distribution peak.
            landau_sigma, gauss_sigma (float): the distribution standard deviations.
        
        Returns:
            value: total * step. This represents one Langaus convolution value.
        """
        
        if landau_sigma <= 0 or gauss_sigma <= 0:
            return 0.0
        
        xmin = x - 5.0 * gauss_sigma
        xmax = x + 5.0 * gauss_sigma
        
        nsteps = 200
        step = (xmax - xmin) / nsteps
        
        total = 0.0
        
        for i in range(nsteps):
        
            xx_landau = xmin + (i + 0.5) * step
        
            landau = ROOT.TMath.Landau(xx_landau, mpv, landau_sigma, True)
        
            gaussian = ROOT.TMath.Gaus(x, xx_landau, gauss_sigma, True)
        
            total += landau * gaussian
        
        return total * step

    def fit_mip(self, data: list, name: str, xmin: float, xmax: float):
        """
        This method sets up the MIP calibration.

        Parameters:
            data (array-like): the simulation branch to be fitted.
            name (string): the name of the fit.
            xmin, xmax (floats): the maximum and minimum fittable domain.

        Returns:
            mpv, mpv_error (floats): distribution modal value and error.
        """


        # Start by creating the histogram 

        hist_min = 0.0
        hist_max = 5.0

        nbins = int((hist_max - hist_min) / 0.02)   # 20 keV bins
        
        hist = ROOT.TH1D(name, name, nbins, hist_min, hist_max)

        for value in data:
            hist.Fill(float(value))

        # Now fit bins strictly inside requested range

        x_values = []
        counts = []

        bin_width = hist.GetBinWidth(1)

        for i in range(1, nbins + 1):

            x = hist.GetBinCenter(i)
            if x < xmin or x > xmax:
                continue

            y = hist.GetBinContent(i)

            if y <= 0:
                continue

            x_values.append(x)
            counts.append(y)

        x_values = np.asarray(x_values)
        counts = np.asarray(counts)

        # Finding the initial peak (mpv) based on the histogram

        peak_index = np.argmax(counts)
        peak = x_values[peak_index]
        max_content = counts[peak_index]

        print()
        print("======================================")
        print(name)
        print("======================================")
        print(f"Initial peak = {peak:.4f} MeV")
        print(f"Fit range    = {xmin:.2f} - {xmax:.2f} MeV")


        def expected_counts(mpv: list, landau_sigma: float, gauss_sigma: float, amplitude: float):
            """
            Here we find the expected counts based on the langaus model

            Parameters:
                mpv (array-like): most-probable value, the distribution peak.
                landau_sigma, gauss_sigma (float): the distribution standard deviations.
                amplitude (float): length of the data. 

            Returns:
                array: values

            """

            values = []

            for x in x_values:

                convolution = self.langaus_value(x, mpv, landau_sigma, gauss_sigma)

                # convolution is a probability density.
                # Multiply by bin width to obtain probability
                # contained in the histogram bin.
                expected = (amplitude * convolution * bin_width)

                values.append(expected)

            return np.asarray(values)


        def nll(mpv: list, landau_sigma: float, gauss_sigma: float, amplitude: float):
            """
            Extended Poisson negative log-likelihood.

            Parameters:
                mpv (array-like): most-probable value, the distribution peak.
                landau_sigma, gauss_sigma (float): the distribution standard deviations.
                amplitude (float): length of the data. 

            Returns:
                value: 2.0 * np.sum(term)
            """

            expected = expected_counts(mpv, landau_sigma, gauss_sigma, amplitude)

            # Protect against numerical problems
            expected = np.maximum(expected, 1e-12)

            # Poisson deviance
            term = np.where(counts > 0, expected - counts + counts * np.log(counts / expected), expected)

            return 2.0 * np.sum(term)


        # Running iminuit fit for landau-gaussian

        m = Minuit(nll, mpv=peak, landau_sigma=0.2, gauss_sigma=0.3, amplitude=len(data))

        m.limits["mpv"] = (xmin, xmax)
        m.limits["landau_sigma"] = (0.05, 2.0)
        m.limits["gauss_sigma"] = (0.01, 1.0)
        m.limits["amplitude"] = (1.0, 1e7)

        # For -2 log likelihood
        m.errordef = Minuit.LIKELIHOOD

        print()
        print("Running iminuit minimisation...")

        m.migrad()

        if not m.valid:
            print("WARNING: MIGRAD did not converge.")
            print(m.fmin)

        m.hesse()

        # Printing out the results for the users to see

        mpv = m.values["mpv"]
        mpv_error = m.errors["mpv"]

        landau_sigma = m.values["landau_sigma"]
        gauss_sigma = m.values["gauss_sigma"]

        print()
        print(f"iminuit valid = {m.valid}")
        print(f"NLL/deviance   = {m.fval:.3f}")

        print()
        print(f"MPV            = {mpv:.6f} MeV")
        print(f"MPV error      = {mpv_error:.6f} MeV")
        print(f"Landau sigma   = {landau_sigma:.6f} MeV")
        print(f"Gaussian sigma = {gauss_sigma:.6f} MeV")
        print(f"Amplitude      = {m.values['amplitude']:.3f}")

        # Creating and saving the relevant plots

        canvas = ROOT.TCanvas("c_" + name, name, 900, 700)
        canvas.SetLeftMargin(0.15) 

        hist.GetXaxis().SetTitle("Energy deposited per hit [MeV]")
        hist.GetYaxis().SetTitle("Entries")

        # Change hist axis

        hist.GetXaxis().SetRangeUser(0, 10)
        hist.Draw()


        # ROOT function for visualisation only.
        # The minimisation itself was done by iminuit.

        def root_model(x, p):

            return (p[3] * self.langaus_value(x[0], p[0], p[1], p[2]) * bin_width)


        fit_func = ROOT.TF1("fit_" + name, root_model, xmin, xmax, 4)
        fit_func.SetParameters(mpv, landau_sigma, gauss_sigma, m.values["amplitude"])
        fit_func.SetLineColor(ROOT.kRed)
        fit_func.SetNpx(1000)
        fit_func.Draw("same")

        canvas.SaveAs(os.path.join(self.plotting_directory, rf"{name}.png"))

        return mpv, mpv_error

    def perform_fit(self, fit_min=1.3, fit_max=3):
        """
        Method to execute a MIP calibration on the strip layers.
        """

        mip, err = self.fit_mip(self.edeps, "MIP", fit_min, fit_max)
        
        output = np.array([mip, err])
        
        # Now save the values to a CSV
        
        with open(os.path.join(self.plotting_directory, 'MIP_Calibration.csv'), 'w', newline='') as file:
            writer = csv.writer(file, delimiter=',')
            writer.writerow(["MIP", "Error"])
            writer.writerow(output)

        return output


class ECAL_Resolution:
    """Determines the ECAL fractional resolution from sample electron data"""
    
    def __init__(self, input_directory: str, plotting_directory: str, calibration: list):
        """
        Initial method to collect the sum of energy deposits 
        across the events in a directory of simulation files.
        """
        self.plotting_directory = plotting_directory
    
        self.calibration = float(np.asarray(calibration).ravel()[0])

        if self.calibration <= 0:
            raise ValueError(f"Calibration must be positive, got {self.calibration}")

        files = glob.glob(os.path.join(input_directory, "*.root"))
        if not files:
            raise FileNotFoundError(
                f"No .root files found in {input_directory!r} — "
                "check the path is absolute and visible on this node."
            )
    
        def energy_key(path):
            m = re.search(r"(\d+(?:\.\d+)?)GeV", path)
            return float(m.group(1)) if m else float("inf")
    
        files.sort(key=energy_key)
    
        self.beam_energies_MeV = 1000*np.array([energy_key(f) for f in files])   # GeV -> MeV
        self.edep_sum_array = []

        for file in files:
            with SimFileReader(file) as sim:
                sim.view("sim_hits", "std::vector<SHiP::SimHit>")
                event_sums = np.empty(len(sim), dtype=np.float64)
                
                for i in sim.entries():
                    hits = sim["sim_hits"](i)
                    event_sums[i] = np.sum([h.energy_deposit for h in hits 
                                            if h.position[2] < 500]) / self.calibration
                    del hits

            self.edep_sum_array.append(event_sums)

        print(f"Read {len(files)} files, "
              f"{sum(len(e) for e in self.edep_sum_array)} events total")

        self.edep_sum_array = 1000*np.array(self.edep_sum_array)  # GeV -> MeV

        print("Please wait, this program takes around 10 minutes")
        print("to run its fits and output the plots")

    def gaussian_fit(self, data: list, beam_energy: list):
        """
        Method to do a guassian fit with iminuit
        on the histogram of energy deposits across
        simulated events.

        Parameters:
            data (array-like): the simulation branch to be fitted.
            beam_energy (array-like): the beam energies used.

        Returns:
            data structure containing the fit parameters
        """

        data = np.asarray(data, dtype=float)
        data = data[np.isfinite(data)]
        data = data[data > 0]

        if len(data) < 10:
            print("Not enough entries for Gaussian fit.")
            return None

        # Initial estimates
        mean0 = np.mean(data)
        sigma0 = np.std(data)

        # Restrict fit to a reasonable region around the response peak
        xmin = mean0 - 2.5 * sigma0
        xmax = mean0 + 2.5 * sigma0

        fit_data = data[(data >= xmin) & (data <= xmax)]

        if len(fit_data) < 10:
            print("Not enough entries inside Gaussian fit range.")
            return None

        # Producing the binned histogram

        nbins = 100

        counts, edges = np.histogram(
            fit_data,
            bins=nbins,
            range=(xmin, xmax)
        )

        centers = 0.5 * (edges[:-1] + edges[1:])
        bin_width = edges[1] - edges[0]

        # Poisson uncertainties
        errors = np.sqrt(counts.astype(float))

        # Avoid zero-error bins
        errors[errors == 0] = 1.0


        def gaussian(x: list, amplitude: float, mean: float, sigma: float):
            """
            Gaussian fit.

            Parameters:
                x (array-like): x-data to be fitted.
                amplitude, mean, sigma (float): model parameters.

            Returns:
                Values of the guassian fit.
            """
            return (amplitude * np.exp(-0.5 * ((x - mean) / sigma) ** 2))

        # Model amplitude is counts per bin
        amplitude0 = np.max(counts)


        def chi2(amplitude: float, mean: float, sigma: float):
            """
            Method to determine the chi-squared of a 
            fit.

            Parameters:
                amplitude, mean, sigma (float): model parameters.

            Returns:
                The chi-square value
            """

            expected = gaussian(centers, amplitude, mean, sigma)

            return np.sum(((counts - expected) / errors) ** 2)

        # iminuit fit

        m = Minuit(chi2, amplitude=amplitude0, mean=mean0, sigma=sigma0)
        m.errordef = Minuit.LEAST_SQUARES

        m.limits["amplitude"] = (0, None)
        m.limits["sigma"] = (1e-6, None)
        m.limits["mean"] = (xmin, xmax)

        print("Running iminuit Gaussian minimisation...")

        m.migrad()
        m.hesse()


        # Printing the results of the iminuit fit for the user to see

        fitted_mean = m.values["mean"]
        fitted_sigma = abs(m.values["sigma"])

        mean_error = m.errors["mean"]
        sigma_error = m.errors["sigma"]

        resolution = fitted_sigma / fitted_mean
        resolution_percent = 100.0 * resolution

        chi2_value = m.fval
        ndof = len(counts) - 3

        print()
        print(f"iminuit valid       = {m.valid}")
        print(f"chi2                = {chi2_value:.3f}")
        print(f"ndof                = {ndof}")
        print(f"chi2/ndof           = {chi2_value / ndof:.3f}")
        print(f"Mean                = {fitted_mean:.6f} MIP")
        print(f"Mean error          = {mean_error:.6f} MIP")
        print(f"Sigma               = {fitted_sigma:.6f} MIP")
        print(f"Sigma error         = {sigma_error:.6f} MIP")
        print(f"Resolution sigma/mu = {resolution:.6f}")
        print(f"Resolution          = {resolution_percent:.3f} %")


        # Plotting the results of the iminuit for the user to see

        hist = ROOT.TH1D(
            f"h_{beam_energy}",
            f"{beam_energy} MeV electron response;Energy [MIP];Events",
            nbins,
            xmin,
            xmax
        )

        for value in fit_data:
            hist.Fill(float(value))

        canvas = ROOT.TCanvas(f"c_{beam_energy}", f"{beam_energy} MeV", 900, 700)

        hist.Draw("HIST")

        fit_function = ROOT.TF1(f"fit_{beam_energy}", "[0]*exp(-0.5*((x-[1])/[2])^2)", xmin, xmax)

        fit_function.SetParameters(m.values["amplitude"], fitted_mean, fitted_sigma)

        fit_function.SetLineWidth(2)
        fit_function.Draw("SAME")

        canvas.SaveAs(os.path.join(self.plotting_directory, f"electron_response_{beam_energy}MeV.png"))

        return {
            "energy_MeV": beam_energy,
            "mean_MIP": fitted_mean,
            "mean_error_MIP": mean_error,
            "sigma_MIP": fitted_sigma,
            "sigma_error_MIP": sigma_error,
            "resolution": resolution,
            "resolution_percent": resolution_percent,
            "chi2": chi2_value,
            "ndof": ndof,
            "fit_valid": m.valid,
            "entries": len(data)
            }


    def perform_fit(self):
        """
        Performs the energy resolution fit.

        Returns:
            Plot of fractional energy resolution vs. beam energy
        """

        results = []
        energies = []

        for energy, sums in zip(self.beam_energies_MeV, self.edep_sum_array):
            r = self.gaussian_fit(sums, energy)
            if r is not None:
                results.append(r)
                energies.append(energy)

        if not results:
            raise RuntimeError("No successful Gaussian fits - check your input files.")

        energies = np.asarray(energies, dtype=float)
        frac_res = np.array([r["resolution"] for r in results])

        results = np.array(results)

        dtype = [
            ("energy_MeV", "f8"),
            ("mean_MIP", "f8"),
            ("mean_error_MIP", "f8"),
            ("sigma_MIP", "f8"),
            ("sigma_error_MIP", "f8"),
            ("resolution", "f8"),
            ("resolution_percent", "f8"),
            ("chi2", "f8"),
            ("ndof", "i4"),
            ("fit_valid", "?"),
            ("entries", "i4"),
        ]

        output = np.array(
            [
                (
                    r["energy_MeV"],
                    r["mean_MIP"],
                    r["mean_error_MIP"],
                    r["sigma_MIP"],
                    r["sigma_error_MIP"],
                    r["resolution"],
                    r["resolution_percent"],
                    r["chi2"],
                    r["ndof"],
                    r["fit_valid"],
                    r["entries"],
                )
                for r in results
            ],
            dtype=dtype
        )

        output = np.array(output)

        columns = np.array(["energy_MeV", 
                            "mean_MIP", 
                            "mean_error_MIP", 
                            "sigma_MIP", 
                            "sigma_error_MIP", 
                            "resolution", 
                            "resolution_percent", 
                            "chi2", "ndof", 
                            "fit_valid", 
                            "entries"])

        with open(os.path.join(self.plotting_directory, 'ECAL_Resolution.csv'), 'w', newline='') as file:
                    writer = csv.writer(file, delimiter=',')
                    writer.writerow(columns)
                    for i in range(len(output)):
                        writer.writerow(output[i])


        def fractional_energy_resolution_fit(E, a, c):
            return np.sqrt(a**2/E + c**2)

        def resolution_fit_error(E: list, a: float, c: float, cov_matrix: tuple):
            """
            Calculate propagated errors for risetime derived from radii.

            Parameters:
                E (array-like): Measured E.
                a, c (float): Fit parameters.
                cov_matrix (2D array): Covariance matrix for the fit parameters [a, c].

            Returns:
                tuple: frac_res propagated uncertainties.
            """

            E = np.asarray(E, dtype=float)

            denominator = np.sqrt(a**2 / E + c**2)

            d_y_da = a / (E * denominator)
            d_y_dc = c / denominator

            gradients = np.column_stack((d_y_da, d_y_dc))

            variances = np.einsum("ij,jk,ik->i", gradients, cov_matrix, gradients)

            return np.sqrt(np.maximum(variances, 0))

        # Calculating the error on the simulation data

        frac_resolutions = output["resolution"]
        mean = output["mean_MIP"]
        mean_error = output["mean_error_MIP"]
        sigma = output["sigma_MIP"]
        sigma_error = output["sigma_error_MIP"]
        
        frac_res_error = np.sqrt((sigma_error/mean)**2 + ((sigma * mean_error)/mean**2)**2)

        # Calculating the fit error

        popt, pcov = curve_fit(fractional_energy_resolution_fit, self.beam_energies_MeV, frac_resolutions)
        a, c = popt
        unc_params = np.sqrt(np.diag(pcov))

        fitted_energies = np.linspace(10**3, 10**5, num=10**3)
        fitted_frac_resolutions = fractional_energy_resolution_fit(fitted_energies, a, c)
        fitted_frac_error = resolution_fit_error(fitted_energies, a, c, pcov)

        # Converting into arrays that ROOT can read

        beam_energies_GeV = np.ascontiguousarray(np.asarray(self.beam_energies_MeV, dtype=np.float64) / 1000.0)
        frac_resolutions = np.ascontiguousarray(np.asarray(frac_resolutions, dtype=np.float64))
        ex = np.zeros_like(beam_energies_GeV, dtype=np.float64)
        ey = np.ascontiguousarray(np.asarray(frac_res_error, dtype=np.float64))
        
        
        name = "ECAL_resolution"

        canvas = ROOT.TCanvas("c_" + name, name, 900, 700)

        # Plotting the simulation data

        graph = ROOT.TGraphErrors(len(beam_energies_GeV), beam_energies_GeV, frac_resolutions, ex, ey)
        graph.SetTitle(";E [GeV];#sigma_{E}/E")
        graph.GetXaxis().SetTitle("E [GeV]")
        graph.GetYaxis().SetTitle(r"$\frac{\sigma_E}{E}")
        graph.SetMarkerStyle(20)
        graph.SetMarkerColor(ROOT.kBlue)
        graph.SetLineColor(ROOT.kBlue)
        graph.Draw("AP")

        graph.GetYaxis().SetRangeUser(0, 0.086)

        canvas.Update()

        # Plotting the fitted fractional resolutions

        fit_curve = ROOT.TGraph(len(fitted_energies), fitted_energies/1000.0, fitted_frac_resolutions)
        fit_curve.SetLineColor(ROOT.kRed)
        fit_curve.SetLineWidth(2)
        fit_curve.Draw("L SAME")

        graph.SetName("data")
        fit_curve.SetName("fit")

        # Plotting the legend

        legend = ROOT.TLegend(0.55, 0.65, 0.88, 0.88)
        legend.SetBorderSize(0)
        legend.SetFillStyle(0)
        legend.SetTextSize(0.035)
        legend.SetTextAlign(12)   # left-aligned text next to the marker

        legend.AddEntry(graph, "Simulation", "p")
        legend.AddEntry(fit_curve, r"\frac{\sigma_{E}}{E} = \sqrt{\frac{a^{2}}{E} + c^{2}}", "l")
        legend.AddEntry(fit_curve, rf"a = ({np.abs(a)/np.sqrt(1000)*100:.2f} \pm {unc_params[0]/np.sqrt(1000)*100:.2f}) \%", "l")
        legend.AddEntry(fit_curve, rf"c = ({c*100:.2f} \pm {unc_params[1]*100:.2f}) \%", "l")
        legend.Draw("SAME")

        # Saving the canvas
        
        canvas.SaveAs(os.path.join(self.plotting_directory, "SplitCalGap_energy_resolution.png"))
