# **LLM Experiments for ML Trace**

This repo is designed to facilitate experiments with **Large Language Models (LLMs)** on the golden data set for ML Trace. It provides tools for evaluating model responses and analyzing performance metrics.

## **Features**
- **Experiment with different prompts, response formats, and configurations**
- **Evaluate model performance** using precision, recall, F1-score, and confusion matrices
- **Built in Parallel processing** for faster execution of multiple queries
- **Visualization tools** for analyzing results
- **Updated to support category level experiments**

## **Caveats** (WIP on the the below)
- **Uber code files are missing in golden data set**
- **Can only test for 1 category in a given experiment run**
- **Llama not suported**


## **Requirements**
- Connect to a DSW session - You need a **'DSW Blank Snapshot'** so create a new Session if required
- In the terminal, activate conda env for Python 3.10
    ```sh
    conda activate $VIRTUAL_ENV_DIR/python310
    ```
    If you see this error - 'conda: command not found', run source '~/.bashrc' & retry 
- Install dependencies using:
    ```sh
    pip install -r requirements.txt
    ```
- Setup the golden dataset:
    - Download this [CSV file](https://drive.google.com/file/d/1TFtHXxinJ_34d-UQhjDlgiGE1D816J8H/view?usp=drive_link) & move it to the [\_\_data__](__data__) folder. 
    - Execute the below command
        ```sh
        python setup.py
        ```
## **Usage**
[Open the Notebook](playground.ipynb)

Define the Experiment using the 'ExperimentRunner' class in the [experiment_runner](experiment_runner.py)
Pass in the model to be used, the system prompt to use (the code file is passed in as user prompt), the datasets to be used in the experiment & a description for your experiment

Modify prompts and parameters as needed to fine-tune performance.
There is an example provided in the notebook for referece

[View some sample prompts](__data__/__prompts__/)

Llama doesnt support structured output, so it needs additional prompting - [Sample prompt](__data__/__prompts__/riskassessment_unstructured.txt)
