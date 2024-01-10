# Module from https://michelangelo-studio.uberinternal.com/file/e54df94d-1e8e-47b3-8117-2b9b4818448a 
from requests import get, post
from json import loads, dumps
from pandas import DataFrame
from numpy import array
from math import ceil
import json

#Get your Jira Token at: https://jira.uberinternal.com/oidauth/offline
  
def option_with_child_clean(x):
    if x is None:
        return None
    else:
        if x.get('child',None):
            return x.get('value', None) + ' - ' + x['child'].get('value', '')
        else:
            return x.get('value', None)

class UberJira3(object):
    """
    Create a call to JIRA api. Instantiate the Jira object using your api token. 
    Then request Filter metadata using a saved JIRA filter number with requestFilter().
    Then query for rows from the filter using pullFilter().
    """
    def __init__(self, token):
        self.headersGet = {
        'Cookie': 'auth-openid=' + token
        }
        self.headersPost = {
            'Cookie': 'auth-openid=' + token,
            'Content-Type': "application/json",
            'X-Atlassian-Token': "no-check"
        }
        self.searchURL = 'https://jira.uberinternal.com/rest/api/2/search'
        self.clean_rules = {
            """
                The keys from this dict are the types of the fields found in "schema":{"type": <TYPE>} 
                in each field from : https://jira.uberinternal.com/rest/api/2/field
            """
            
            'any' : lambda x: None,
            'array' : lambda x: None if x is None else x[0].get('name', None),
            'comments-page' : lambda x: None if x is None else comment['body'] in x.get('comments', None),
            'date' : lambda x: None if x is None else x,
            'datetime' : lambda x: None if x is None else x,
            'issuetype' : lambda x: None if x is None else x.get('name', None),
            'number' : lambda x: None if x is None else x ,
            'option' : lambda x: None if x is None else x.get('value', None),
            'option-with-child' : option_with_child_clean, 
            'priority' : lambda x: None if x is None else x.get('name', None),
            'progress' : lambda x: None if x is None else x.get('progress', None),
            'project' : lambda x: None if x is None else x.get('name', None),
            'resolution' : lambda x: None if x is None else x.get('name', None), # To be checked
            'sd-approvals' :  lambda x: None if x is None else x.get('name', None), # To be checked
            'sd-customerrequesttype' : lambda x: None if x is None else x.get('requestType', {}).get('name', None), # To be checked
            'sd-servicelevelagreement' : lambda x: None if x is None else x.get('name', None),
            'securitylevel' : lambda x: None if x is None else x.get('name', None),
            'status' : lambda x: None if x is None else x.get('name', None),
            'string' : lambda x: None if x is None else x,
            'timetracking' : lambda x: None if x is None else x.get('name', None), # To be checked
            'user' : lambda x: None if x is None else x.get('displayName', None),
            'version' : lambda x: None if x is None else x, # To be checked
            'votes' : lambda x: None if x is None else x.get('votes', None),
            'watches' : lambda x: None if x is None else x.get('watchCount', None),
            
            # array types workaround
            'array_component': lambda x: None if not x else x[0].get('name', None),
            'array_issuelinks': lambda x: None if not x else x[0].get('name', None), # To be checked
            'array_option': lambda x: None if not x else [elem.get('value', None) for elem in x],
            'array_sd-customerorganization': lambda x: None if not x else x[0].get('name', None), # To be checked
            'array_string': lambda x: None if not x else str(x),
            'array_user': lambda x: None if not x else x[0].get('displayName', None),
            'array_version': lambda x: None if not x else x[0] # To be checked
        }
        self.init_jira_params()

    def requestFilter(self,filterNum):
        """
        Provide your filter number as the filterNum argument.
        """
        api_url = 'https://jira.uberinternal.com/rest/api/2/filter/'
        filterUrl = api_url + str(filterNum)
        getFilter = get(filterUrl, headers=self.headersGet)
        self.filterJson = loads(getFilter.text)
        lengthUrl = self.filterJson['searchUrl'] + '&maxResults=1&fields=key'
        getLength = get(lengthUrl,headers=self.headersGet)
        numCases = loads(getLength.text)
        self.numCases = numCases['total']
        print(str(self.numCases) + ' total cases found')
        return(self)

    def pullFilter(self,JiraFields,changeLog=False,rowLimit=1001):
        """
        This method calls JIRA for a list of jira fields and returns a Pandas DF object.
        JiraFields = A list of fieldname strings for your Jira filter.
        rowLimit = The max rows pulled. Use -1 for rowLimit to return all rows.

        """
        if rowLimit == -1:
            loopNum = round(self.numCases/1000)+1
        elif rowLimit > 0:
            loopNum = round(rowLimit/1000)+1
        count = 0
        startNum = 0
        cases = []
        openLog = []
        print("Looping {loopNum} times. Row Limit: {row_lim}".format(loopNum=loopNum,row_lim=rowLimit))
        JiraFields = self.translate_jira_fields_to_ids(JiraFields)
        searchfields = ','.join(JiraFields)
        while (count < loopNum):
            searchUrl = self.filterJson['searchUrl'] + '&startAt=' + str(startNum) + '&maxResults=1000' + '&fields=' + str(searchfields)
            getData = get(searchUrl,headers=self.headersGet)
            jsonData = loads(getData.text)
            #Each Jira Case
            for issues in jsonData['issues']:
                caseFields = []
                caseFields.append(issues['key'])
                #Each Column
                for field in JiraFields:
                    #print(issues['fields'].keys())
                    caseFields.append(issues['fields'].get(field, None))

                cases.append(caseFields)

            print(str(count+1) + ' - Loop(s) Complete')
            count += 1
            startNum += 1000

        JiraFields = ['key'] + JiraFields
        jira_df = DataFrame(array(cases), columns = JiraFields)
        return(jira_df)
    
    def pullChangeLog(self,rowLimit=1001):
        """
        This method calls JIRA for a changelog of the given cases and returns a Pandas DF object.
        """
        if rowLimit == -1:
            loopNum = round(self.numCases/1000)+1
        elif rowLimit > 0:
            loopNum = round(rowLimit/1000)+1
        changeLogField = '&expand=changelog'
        changeField = 'changelog'
        count = 0
        startNum = 0
        cases = []
        openLog = []
        print("Looping {loopNum} times. Row Limit: {row_lim}".format(loopNum=loopNum,row_lim=rowLimit))
        while (count < loopNum):
            searchUrl = self.filterJson['searchUrl'] + '&startAt=' + str(startNum) + '&maxResults=1000' + str(changeLogField)
            getData = get(searchUrl,headers=self.headersGet)
            jsonData = loads(getData.text)
            for issues in jsonData['issues']:
                #Each Case's Changelog
                for changes in issues['changelog']['histories']:
                    for item in changes['items']:
                        if item['field'] == 'status':
                            caseFields=[]
                            caseFields.append(issues['key'])
                            caseFields.append(changes['created'])
                            caseFields.append(item['fromString'])
                            caseFields.append(item['toString'])
                            cases.append(caseFields)
            count += 1
            startNum += 1000
        ChangeFields = ['key','created','fromStatus','toStatus']
        changeLog_df = DataFrame(array(cases), columns = ChangeFields)
        return(changeLog_df)
    
    def translate_jira_fields_to_ids(self, jira_fields):
        """
            This method translates the Jira Fields given by name to its Id's.
        """
        return [self.dict_name2id[name.lower()] for name in jira_fields]
    
    def create_field2type(self):
        """
            This method creates the field2type dictionary. If the type is an array, 
            then the workaround is to concatenate array with its content types, separated by an '_'.
            This is due to the difficulty to treat the array type in the self.clean_rules dictionary.
        """
        field2type = {}
        for field in self.jira_fields_metadata:
            if field.get('schema') and field.get('schema')['type'] != 'array':
                field2type[field['id']] = field['schema']['type']
            elif field.get('schema'):
                field2type[field['id']] = field['schema']['type'] #+ '_' + field['schema']['items']
        return field2type
    
    def init_jira_params(self):
        """
            This method loads the fields from JIRA API and create mappings of the fields and its metadata.
        """
        self.jira_fields_metadata = json.loads(get('https://jira.uberinternal.com/rest/api/2/field', headers=self.headersGet).text)
        self.dict_id2name = {field['id'] : field['name'].lower() for field in self.jira_fields_metadata}
        self.dict_name2id = {name : id for (id, name) in self.dict_id2name.items()}
        self.fields_none_types = set([field['id'] for field in self.jira_fields_metadata if field.get('schema', 'nao') == 'nao' ])
        self.field2type = self.create_field2type()
        self.field2type['key'] = 'string'
        self.fields_types = set([field['schema']['type'] for field in self.jira_fields_metadata if field.get('schema') ])
            
    def clean_jira_df(self, df):
        """
            This method cleans the dataframe returned from the pullFilter method,
            according to the self.clean_rules dictionary.
        """
        new_df = df.copy()
        for col in df:
            new_df[col] = df[col].apply(self.clean_rules[self.field2type[col]])
        new_df.rename(columns = self.dict_id2name, inplace=True)
        new_df['url'] = 'https://jira.uberinternal.com/browse/' + new_df['key']
        return new_df
        


    def pullAssigneeChangeLog(self,rowLimit=1001,verbose=True):
        """
        This method calls JIRA for a changelog of the given cases and returns a Pandas DF object.
        """
        if rowLimit == -1:
            loopNum = floor(self.numCases/1000)+1
        elif rowLimit > 0:
            loopNum = floor(rowLimit/1000)+1
        changeLogField = '&expand=changelog'
        changeField = 'changelog'
        count = 0
        startNum = 0
        cases = []
        openLog = []
        if verbose:
            print("Looping {loopNum} times. Row Limit: {row_lim}".format(loopNum=loopNum,row_lim=rowLimit))
        while (count < loopNum):
            searchUrl = self.filterJson['searchUrl'] + '&startAt=' + str(startNum) + '&maxResults=1000' + str(changeLogField)
            getData = get(searchUrl,headers=self.headersGet)
            jsonData = loads(getData.text)
            for issues in jsonData['issues']:
                caseFields=[] #Add the 'key', case created_ts, assignee_created_ts
                case_key = issues['key']
                caseFields.append(case_key)
                case_create_ts = issues['fields']['created']
                caseFields.append(case_create_ts)
                assignee_ts = None
                
                #Each Case's Changelog
                #for changes in issues['changelog']['histories']:
                for changes in issues['changelog']['histories']:
                    for item in changes['items']:
                        if item['field'] == 'assignee' and item['fromString']==None: # If we find a change in assignee from None status
                            if assignee_ts == None: #And no assignee ts so far,
                                assignee_ts = changes['created'] #add the ts to our cases
                            elif assignee_ts != None and changes['created'] < assignee_ts: #And we already have an assignee_ts more recent for the case
                                assignee_ts = changes['created'] #trade out for the older ts
                            else:
                                1==1                            
                        else:
                            1==1
                caseFields.append(assignee_ts)
                cases.append(caseFields)


            if verbose:
                print(str(count+1) + ' - Loop(s) Complete')
            count += 1
            startNum += 1000
        ChangeFields = ['key','created','assignee_ts']
        changeLog_df = DataFrame(array(cases), columns = ChangeFields)
        return(changeLog_df)

    def queryJQL(self,JiraFields,query,start=0,maxResults=100):
        print('Getting data:')

        JiraFields = self.translate_jira_fields_to_ids(JiraFields)
        
        payload = {
            'jql': query,
            'maxResults': maxResults,
            'startAt': start,
            'fields': JiraFields
        }
            
        getResponse = post(self.searchURL, headers=self.headersPost, data=dumps(payload))
        data = loads(getResponse.text)
        
        
        cases = []
        try:
            for issue in data['issues']:
                caseFields = []
                caseFields.append(issue['key'])
                for field in JiraFields:
                    caseFields.append(issue['fields'][field])
                cases.append(caseFields)
        except:
            pass
            
        print(len(cases))
        
        if len(cases) == 1000:
            cases += self.queryJQL(caseFields,query,start+1000,maxResults)
        return cases
    
    def parse_cases(self, data, fields, changelog):
        # Initialize your 2d array
        cases = []

        # Loop through the data from the JSON result
        for issue in data['issues']:
            # Initilaize a new row of data
            row = []
            # Add the issue key
            row.append(issue['key'])

            # Pull the data from each field
            for field in fields:
                row.append(issue['fields'].get(field, None))
            if changelog:
                row.append(issue.get('changelog', None))
            # Add to your 2d array
            cases.append(row)

        return cases

    def jql_pull(self, query, fields, changelog=False):
        # Set-up a payload to pass w/ headers and URL to use POST request

        fields = self.translate_jira_fields_to_ids(fields)
        
        payload = {
            'jql': query,
            'maxResults': 1000,
            'startAt': 0,
            'fields': fields  # comment out to pull all fields
        }

        # Extra parameter required to get changelog
        if changelog:
            payload['expand'] = ['changelog']

        # POST request
        getResponse = post(self.searchURL, headers=self.headersPost,
                           data=dumps(payload))
        # Raise exception if not 200
        getResponse.raise_for_status()
        # Extract data
        data = loads(getResponse.text)
        # Check if query was successful b/c JIRA API returns 200 despite
        # malformed JQL, etc.
        if 'total' not in data.keys():
            raise data
        # Extract total case number
        total_cases = data['total']
        # Find the number of times we need to call the API using the built-in
        # limit of 1000 cases per call. Round up because you need to pull the
        # last set of cases (that will be less than 1000 in count)
        # e.g. 4100 cases will result in a limit of 5, pulling a max of 1000
        # cases per loop
        loop_limit = int(ceil(total_cases / 1000))

        # Initialize the storage variable,
        # parse the first set of cases, extracting the relevant data
        # (using your fields + issue key)
        cases = self.parse_cases(data, fields, changelog)

        # Loop the number of times required
        for i in range(loop_limit):
            # Start at the next page of results
            payload['startAt'] += 1000
            # POST request
            response = post(self.searchURL, headers=self.headersPost,
                            data=dumps(payload))
            # Raise exception if not 200
            response.raise_for_status()
            # Extract
            data = loads(response.text)
            # Parse/Transform
            cases += self.parse_cases(data, fields, changelog)
        # Update the fields var to include issue key column
        fields = ['key'] + fields + ['changelog'] if changelog else ['key'] + fields
        # Transform 2d array into pd.DataFrame
        df = DataFrame(cases, columns=fields)

        print(str(df.shape[0]) + ' total cases found')
        return df
    

if __name__ == '__main__':
    application.run(debug=True);