namespace go vehicles
namespace py vehicles
namespace java com.uber.infra.vehicles

//
// Errors definitions
//
/** ErrorMissingParameter means a parameter is missing */
const string ErrorMissingParameter = "ErrorMissingParameter"

/** ErrorMissingAttribute means a attribute you are looking for is missing */
const string ErrorMissingAttribute = "ErrorMissingAttribute"

/** ErrorNotImplemented means the method isn't implemented */
const string ErrorNotImplemented = "ErrorNotImplemented"

/** ErrorNotFound means the thing you are looking for doesn't exist */
const string ErrorNotFound = "ErrorNotFound"

/** ErrorBadArgument means you passed something you shouldn't have */
const string ErrorBadArgument = "ErrorBadArgument"

/**
 * ErrorAlreadyExists means the thing you are creating already exists.
 * NOTE: This is not guaranteed to be returned in all cases when the thing already exists, in some
 * flows you might just get a standard success response.
 */
const string ErrorAlreadyExists = "ErrorAlreadyExists"

/**
 * ErrorAlreadyDeleted means the thing you are deleting has already been deleted.
 * NOTE: This is not guaranteed to be returned in all cases when the thing has already been deleted,
 * in some flows you might just get a standard success response.
 */
const string ErrorAlreadyDeleted = "ErrorAlreadyDeleted"

/** ErrorUnexpectedError means the error wasn't expected. */
const string ErrorUnexpectedError = "ErrorUnexpectedError"

/** ErrorEndOfResult means the designated action has exhausted all results. */
const string ErrorEndOfResult = "ErrorEndOfResult"

/**
 * ErrorNoOp means the action you were trying to perform had no effect. This is not necessarily
 * a bad thing...
 */
const string ErrorNoOp = "ErrorNoOp"

/** ErrorContextDeadlineInsufficient means the context deadline of the passed-in context was not
 * long enough. This is likely because the context had too short of a deadline. If these are seen
 * frequently when Vehicles is healthy, consider checking the deadline on the consumer's end and
 * failing early (instead of calling) if the remaining time for the context is too short.
 * On our end, this could be caused by:
 * - Not enough time allotted, so we immediately fail the request instead of attempting to complete
 * - We attempt to complete the request but deadline reached before processing complete
 * - Slowdown or reduced performance in Vehicles service or its dependencies, causing this
 *   error even when the specified deadline was reasonable
 */
const string ErrorContextDeadlineInsufficient = "ErrorContextDeadlineInsufficient"

/**
 * ErrorOverloadedError is when system is in overloaded state hence this request is dropped (using QALM!)
 * to reduce load.
 */
const string ErrorOverloadedError = "ErrorOverloadedError"

/** ErrorNotAuthenticated means there is no authn */
const string ErrorNotAuthenticated = "ErrorNotAuthenticated"

/** ErrorNotAuthorized means there is no authz */
const string ErrorNotAuthorized = "ErrorNotAuthorized"

/** ErrorHyperbahn means there're issues with Hyperbahn */
const string ErrorHyperbahn = "ErrorHyperbahn"

/** ErrorGPSAlreadyAttached means the GPS device is already attached to another vehicle */
const string ErrorGPSAlreadyAttached = "ErrorGPSAlreadyAttached"

/** ErrorGPSAttachedOnMoreThanOneVehicle means that the GPS device was found to be attached on more than 1 vehicle */
const string ErrorGPSAttachedOnMoreThanOneVehicle = "ErrorGPSAttachedOnMoreThanOneVehicle"

/** ErrorEitherVendorNameORDeviceIDEmpty means that either deviceID or vendorName is empty */
const string ErrorEitherVendorNameORDeviceIDEmpty = "ErrorEitherVendorNameORDeviceIDEmpty"

/** ErrorGPSAttachedOnDeletedVehicle means that the GPS device was found to be attached on a deleted vehicle */
const string ErrorGPSAttachedOnDeletedVehicle = "ErrorGPSAttachedOnDeletedVehicle"

/** Constant strings for Inventory Status */
const string INVENTORY_STATUS_ASSIGNED_TO_REPOSSESSOR = "assigned_to_repossessor"
const string INVENTORY_STATUS_AT_DEALERSHIP_HELP_REQUESTED = "at_dealership_help_requested"
const string INVENTORY_STATUS_AT_DEALERSHIP_PER_GPS = "at_dealership_per_gps"
const string INVENTORY_STATUS_AT_DEALERSHIP_PER_PARTNER = "at_dealership_per_partner"
const string INVENTORY_STATUS_AT_DEALERSHIP_PER_REPOSSESSOR = "at_dealership_per_repossessor"
const string INVENTORY_STATUS_AT_DEALERSHIP_RECONDITIONING = "at_dealership_reconditioning"
const string INVENTORY_STATUS_BANKRUPTCY_FILED = "bankruptcy_filed"
const string INVENTORY_STATUS_DELIVERY_ATTEMPT_FAILED = "delivery_attempt_failed"
const string INVENTORY_STATUS_FUNDED = "funded"
const string INVENTORY_STATUS_IMPOUNDED = "impounded"
const string INVENTORY_STATUS_IN_MAINTENANCE = "in_maintenance"
const string INVENTORY_STATUS_PENDING_REGISTRATION = "pending_registration"
const string INVENTORY_STATUS_READY_FOR_REASSIGNMENT = "ready_for_reassignment"
const string INVENTORY_STATUS_REPOSSESSED = "repossessed"
const string INVENTORY_STATUS_REQUESTED_TO_REPOSSESS = "requested_to_repossess"
const string INVENTORY_STATUS_RESERVED = "reserved"
const string INVENTORY_STATUS_STOLEN = "stolen"
const string INVENTORY_STATUS_TOTALED = "totaled"
const string INVENTORY_STATUS_UNABLE_TO_REPOSSESS = "unable_to_repossess"

/** self driving vehicle OEMs */
typedef string SelfDrivingVendor

/** self driving vehicle OEMs */
const SelfDrivingVendor SELF_DRIVING_VENDOR_ATG = "atg"

/**
 *The maximum page size of bulk vehicle fetch endpoints' request.
 * This value may change - Make sure your code do not hard code and is able to handle a different value.
 * Note, the limit of vehicles you can fetch is "infinite" - you just need to fetch them
 * in batches.
 */
const i32 MAX_BATCH_SIZE = 1000

/**
 * The default page size of bulk vehicle fetch endpoints' request. When input limit is smaller than
 * this number, it'll be rounded up to it.
 */
const i32 DEFAULT_BATCH_SIZE = 10

/** The maximum number of characters in a single Note */
const i32 MAX_NOTE_LENGTH = 8192

// Shared types and structs
//

typedef string UUID;
typedef i64 DATETIME;

/**
 * Options for paging search results
 *
 * To get a specific page of results, use `limit` and `offset`. Calling with no offset
 * is deprecated usage. Please use an offset of 0 to get the first page.
 */
struct PagingOption {
    /**
     * (DEPRECATED) The offset for pagination as a string.
     * Use PagingOption.Offset instead.
     */
    1: optional string pageToken

    /**
     * The number of elements in the desired page.
     * A value greater than MAX_BATCH_SIZE will be capped to MAX_BATCH_SIZE
     * If not specified, the default value will be 10.
     */
    2: optional i64       limit

    /**
     * The field by which to sort the query results. If not specified, the result will not
     * be sorted.
     * If a sorting is desired, both sortField and sortDirection needs to be specified
     * Possible sort fields are:
     *   uuid
     *
     * **NOTE: Due to performance concern, we only support sorting by this field now, and it is not
     * a lexicographical sort. This is because elasticsearch does NOT sort _id like a simple string.
     * It only provides a consistent sorting order, meaning paging with offset will not skip or
     * duplicate results, assuming no new documents that meet your search criteria are indexed
     * while you page through results.
     */
    3: optional string sortField

    /**
     * The direction of the sortDirection in which to sort the query results.
     * Valid directions are "asc" and "desc".
     */
    4: optional string sortDirection

    /**
     * The index of the first element of the desired page.
     * A value greater than MAX_BATCH_SIZE will be capped to MAX_BATCH_SIZE.
     * If not specified, the default value will be 0.
     */
    5: optional i64    offset
}

/**
 * Most of PagingResult is only useful in the deprecated PageToken architecture.
 *
 * When using PagingOption.offset, only PagingResult.count is supported.
 */
struct PagingResult {
    /** This is deprecated - do not use. */
    1: optional string nextPage;
    // REMOVED 2: optional i16    estimatedTotalPages;
    // REMOVED 3: optional i16    currentPage;
    /**
     * The total number of all hit records.
     * For example, if there are 2000 vehicles containing a specific vehicle tag
     * and a request to filter by that tag, as well as limit = 10 and offset = 200,
     * count will be 2000 while the number of actual returned results is 10.
     */
    4: optional    i64        count;
    /** This is deprecated - do not use. */
    5: optional i64    estimatedTotalPages;
    /** This is deprecated - do not use. */
    6: optional i64        currentPage;
}

/**
 * Options for cohort search
 */
struct CohortOption {
    /**
     * Token used for this search. Token is returned from a previous request.
     * If this is the first request, leave this field empty.
     */
    1: optional string cohortToken;
    /**
     * The limit is only useful for searchVehiclesOwned and searchVehiclesAuthorized
     * in a way that the limit will cap the items returned, but there is
     * a possibility that the number of vehicles returned is lower than specified,
     * even if this is not the last page.
     *
     * searchVehiclesCohort will not respect the limit at all for performance reasons.
     *
     * If value of the limit is greater than MAX_BATCH_SIZE, will be capped to MAX_BATCH_SIZE.
     * A limit smaller than DEFAULT_BATCH_SIZE will be brought up to DEFAULT_BATCH_SIZE
     */
    2: optional i32 limit;
    /**
     * timeout on how long the cohortToken returned in response should live.
     * if not set, will be 60 (one minute). Consumer should use the token within
     * timeout.
     * This field has a max of 300. Value greater than 300 will be capped to 300.
     * If not passed in, will have a default value of 60.
     * Always honored - determines the nextToken's expiration time in response.
     */
    3: optional i32 timeoutSeconds;
}

/**
 * CohortResult stores metadata about this cohort search response.
 */
struct CohortResult {
    /**
     * The nextToken is the token to be specified in next request to fetch next
     * batch of results. Use it within timeout specified in first request.
     */
    1: optional string  nextToken;
    /**
     * totalCount is the number of total search hits.
     */
    2: optional i32     totalCount;
}

/*
 * AuthorizedToDriverFilters stores the params for getting authorized-to-drive vehicles
 * Entity UUID is the UUID of the driver/partner
 */

enum AuthorizedToDriveType {
    OWNER,
    FLEET,
    RENTER,
    FUTURE_USE_CASE_1,
    FUTURE_USE_CASE_2,
    FUTURE_USE_CASE_3,
    FUTURE_USE_CASE_4,
    FUTURE_USE_CASE_5
}
struct AuthorizedToDriveFilters {
  1: optional UUID entityUUID
  2: optional list<AuthorizedToDriveType> limitTo
}

enum ChangeType {
    CREATE,
    UPDATE,
    DELETE
}

struct ChangeRecord {
    1: required ChangeType type
    2: required DATETIME timestamp
    /**
     * The uuid of the user that made the change
     */
    3: required UUID userUUID
    /**
     * The unique name of the service that called Vehicles service to make the change
     */
    4: optional string serviceName
}

struct Changes {
    1: required ChangeRecord created;
    2: optional ChangeRecord updated;
    3: optional ChangeRecord deleted;
}

struct SimpleColor {
       1: required string hex;
       2: required string slug;
       /**
        * Rosetta translation key for color name
        * ex. "Colors.dark_blue" found here https://rosetta.uberinternal.com/rosetta/repos/vehicles/keys/Colors.dark_blue/translations
        */
       3: required string nameTranslationKey;
       /** English name for this simple color (eg "Dark Blue") */
       4: required string name;
}

struct ColorInfo {
    /** If used as input to AddVehicle or UpdateVehicleColor, only hex should be specified. */
    1: required string hex;
    2: optional string name;
    3: optional string fullName;
    4: optional i64 id;
    /**
     * Info for the closest simple color to this vehicle's exact color. This may change
     * for any given vehicle over time as our list of simple colors changes.
     */
    5: optional SimpleColor simpleColor;
}

/*
 * Following are a list of acceptable device types for vehicle service
 */

/** DEVICE_TYPE_GPS denotes a GPS device. */
const string DEVICE_TYPE_GPS = "gps"

/** DEVICE_TYPE_OBD denotes a OBD device. */
const string DEVICE_TYPE_OBD = "obd"

// DEVICE_TYPE_IMETRIK denotes an iMetrik device.
// const string DEVICE_TYPE_IMETRIK = "imetrik"

/*
 * Device represents one physical device attached to a vehicle. A device is uniquely identified from
 * a tuple of <device_type, vendor_name, device_id>. No duplicated device will be allowed in vehicle
 * service.
 */
struct Device {
    /*
     * deviceType is this device's type. It must be one of the available device types
     * above.
     */
    1: optional string deviceType;
    /*
     * deviceID is this device's unique identifier. Has a max length of 128 bytes.
     */
    2: optional string deviceID;
    /*
     * vendorName is this device's vendor name. Has a max length of 128 bytes.
     */
    3: optional string vendorName;
}


struct AddDeviceToVehicleRequest {
    /*
     * vehicleUUID is the vehicle this device is to be added.
     */
    1: required UUID vehicleUUID;
    /*
     * device is the device to be added. Marking it optional for future expansion but it is required. Will return
     * error if this field is not populated.
     * When adding a device, the full Device struct needs to be filled. Missing fields will get an error.
     * Uniqueness: If a device with the same device type already exists, this add request will fail.
     * Normalization: The following normalization will be applied:
     * 1. All spaces will be trimmed from input strings.
     * 2. All cases will be converted to lower case.
     * 3. After (1) and (2), the device id and vendor name will be capped to first 256 characters.
     */
    2: optional Device device;
}

struct DeleteDeviceFromVehicleRequest {
    /*
     * vehicleUUID is the vehicle this device will be deleted from.
     */
    1: required UUID vehicleUUID;
    /*
     * device is the device to be deleted. Marking it optional for future expansion but it is required. Will return
     * error if this field is not populated.
     * When deleting a device, the full device info needs to be specified. Vehicle Service will try to delete the exact
     * matched device. If not found, will return an error.
     * Normalization: The following normalization will be applied:
     * 1. All spaces will be trimmed from input strings.
     * 2. All cases will be converted to lower case.
     * 3. After (1) and (2), the device id and vendor name will be capped to first 256 characters.
     */
    2: optional Device device;
}

//
// Vehicles Specific Stuff
//

typedef string IMAGE_TYPE;
typedef string URL;

struct VehicleTrait {
    1: required UUID id;
    2: required string name;
    3: optional string description;
    4: optional Changes changes;
}

struct VehicleMake {
    1: required string make;
    2: optional Changes changes;
    3: optional i64    makeID;
    /**
     * Rosetta translation key for vehicle make
     * ex. Volvo is "VehicleMake.11" found here https://rosetta.uberinternal.com/rosetta/repos/vehicles/keys/VehicleMake.11/translations
     */
    4: optional string    translationKey;
}

struct VehicleModel {
    1: required string make;
    2: optional string model;
    3: optional Changes changes;
    4: optional i64    makeID;
    5: optional i64    modelID;
    // DELETED 6: optional list<VehicleTrait> traits;
    // DELETED 7: optional map<string, string> specs;
    /**
     * Rosetta translation key for vehicle model
     * ex. [Honda] Civic is "VehicleModel.10" found here https://rosetta.uberinternal.com/rosetta/repos/vehicles/keys/VehicleModel.10/translations
     */
    8: optional string translationKey;
    /**
     * The form factor of the vehicle. (ex. "CAR")
     * Get the full list of supported form factors using VehicleService::getFormFactors()
     * Source of Truth: "formfactors.vehicle[]" in uConfig https://udeploy.uberinternal.com/service/vehicles-config/uconfig
     */
    9: optional string formFactor;
    /** passenger seating capacity (i.e. not including driver)
     *  This value can be overridden if the capacityOverride field is set on the VehicleFlavorInfo struct
     *  resulting in a different value for this field than what is shown in the vehicle catalog
     */
    10: optional i16 capacity;
}

struct VehicleModelOptions {
    1: required string make;
    2: required string model;
    /**
     * The form factor of the vehicle. (ex. "CAR")
     * Get the full list of supported form factors using VehicleService::getFormFactors()
     */
    3: optional string formFactor;
    /** passenger seating capacity (i.e. not including driver) */
    4: optional i16 capacity;
}

struct VehicleMakeLookup {
    1: required string make;
    2: optional i64    makeID;
}

struct VehicleModelLookup {
    1: required string make;
    2: required string model;
    3: optional i64    makeID;
    4: optional i64    modelID;
}

struct VehicleModelSearchResult {
    1: required list<VehicleModel> items;
    2: optional PagingResult nextPage;
}

struct VehicleFlavor {
    1: required UUID id;
    2: required string make;
    3: required string model;
    4: required i16 year;
    /** trim is a version of a model (ex. Sport Edition, Hybrid, Eco) */
    5: optional string trim;
    /** not used */
    6: optional string style;
    7: optional ColorInfo color;
    8: optional map<IMAGE_TYPE, URL> images;
    // DELETED 9: optional map<string, string> specs;
    10: optional Changes changes;
    // DELETED 11: optional list<VehicleTrait> traits;
    12: optional string countryISO;
    13: optional string source;
    /** fuzzy score is used to debug flavor-image matching */
    14: optional i16 fuzzyScore;
}

struct VehicleFlavorOptions {
    1: required string make;
    2: required string model;
    3: required i16    year;
    /** trim is a version of a model (ex. Sport Edition, Hybrid, Eco) */
    4: optional string trim;
    /** not used */
    5: optional string style;
    6: optional string colorHex;
    7: optional map<IMAGE_TYPE, URL> images;
    8: optional string colorFullName;
    9: optional i64 colorID;
    10: optional string countryISO;
    11: optional string source;
}

struct VehicleMakeSearchResult {
    1: required list<VehicleMake> items;
    2: optional PagingResult nextPage;
}

/*
 * FlavorSearchRequest holds the params needed for vehicles service to  search flavors.
 * It has one required param "FlavorFilters" and one optional param "FlavorOptions"
 * For every "FlavorFilter", year/trim can be nil if you don't have specific value for those.
 * - You can enter either "make/model" or "makeID/modelID" into filter.
 * - if you do not specify any of them, we would reject the search request
 * - if you specify both, we would use "make/model" as the prior one.
 * For "FlavorOptions", the only field we have is "includeHighResImages".
 * - If you need to include high resolution images into the return value, set this field as true.
 * - By default (if you do not specify anything), we would not return high resolution images.
 * Example:
 * {    "request": {
 *             "filters": {
 *                "make": "Toyota",
 *                "model": "Prius",
 *                "year": 2007,
 *            },
 *            "options": {
 *                "includeHighResImages": true,
 *            }
 *        }
 * }
 */
struct FlavorSearchRequest {
    1: required FlavorFilters filters
    2: optional FlavorOptions options
}

struct FlavorFilters {
    1: optional string make
    2: optional string model
    3: optional i64 (js.type = "Long") makeID
    4: optional i64 (js.type = "Long") modelID
    5: optional i16 year
    /** trim is a version of a model (ex. Sport Edition, Hybrid, Eco) */
    6: optional string trim
}

struct FlavorOptions {
    1: optional bool includeLowResImages = true /** default behavior if nothing is passed in. */
    2: optional bool includeHighResImages = false
}

struct VehicleFlavorSearchResult {
    1: required list<VehicleFlavor> items;
    2: optional PagingResult nextPage;
}

struct VehicleTraitSearchResult {
    1: required list<VehicleTrait> items;
    2: optional PagingResult nextPage;
}

struct VehicleTagSearchResult {
    1: required list<string> items;
    2: optional PagingResult nextPage;
}

enum SearchFilterOperator {
    Equal,
    NotEqual,
    GreaterThan,
    LessThan,
    GreaterThanOrEqualTo,
    LessThanOrEqualTo
}

struct NumericFilterWithOperator {
    1: required i64 value
    2: required SearchFilterOperator operator
}

/*
 * If you specify model string, you must also provide a
 * make string to avoid confusion in case multiple vehicle makes
 * have models with the same name.
 */
struct MakeModelNameFilter {
    1: required string make
    2: optional string model
}

/*
 * YearFilters adds filter on the year range.
 * It supports one sided and two sided year ranges.
 * Both sides are inclusive.
 * 0 is treated as not specified.
 */
struct YearFilters {
    1: optional i16 startYear
    2: optional i16 endYear
}

/*
 * ModelFilters adds constraints on the search results by vehicle makes and models.
 * All filters within this struct are connected with OR.
 * ie. ModelFilters(makeModelName=[{Toyota, Prius}], makeIDs=[IDForMazda], modelIDs=[IDFor911])
 * is equivalent to filtering for vehicles that are Toyota Prius or any Mazda or Porsche 911.
 */
struct ModelFilters {
    1: optional list<MakeModelNameFilter> makeModelNames
    2: optional list<i64> makeIDs
    3: optional list<i64> modelIDs
}

/*
 * AssociationFilter specify a single vehicle association to filter on.
 * It's OK to pass in partially filled information. If both are passed in, they will be ANDed
 * together.
 * For example,
 * 1. {associationType = "FINANCIER", entityUUID = <uuid for Goldman Sachs LA}
 *    will search for all vehicles under Goldman Sachs LA as a financier.
 * 2. {associationType = "FINANCIER"} will search for all vehicles with a FINANCIER association on
 *    them.
 */
struct AssociationFilter {
    1: optional AssociationTypeName associationType
    2: optional string entityUUID
}

/*
 * LicensePlateExpirationFilter specifies filtering on license plate expiration.
 * It takes two timestamps in seconds, in Unix format (https://en.wikipedia.org/wiki/Unix_time):
 * minTime and maxTime.
 * If neither minTime nor maxTime is specified, this filter will be ignored.
 * If only minTime is specified, will search for all vehicles with expiration time later than or equal to that.
 * If only maxTime is specified, will search for all vehicles with expiration time earlier than or equal to that.
 * If both times are specified, will search for all vehicles with expiration time between that interval, both
 * end included.
 *
 * Note:
 * 1. If a vehicle has not specified license plate expiration date, it will not match this search.
 * 2. If minTime > maxTime, will not match anything.
 * 3. Passing 0 as value is equivalent to not setting it. i.e. minTime = 0 is equivalent to not setting minTime.
 */
struct LicensePlateExpirationFilter {
    1: optional i64 (js.type = "Date") minTime
    2: optional i64 (js.type = "Date") maxTime
}

/*
 * OdometerFilter specifies filtering on odometer number.
 * It takes two arguments, minKm and maxKm, as odometerKm number.
 * If neither minKm nor maxKm is specified, this filter will be ignored.
 * If only minKm is specified, will search for all vehicles with odometerKm greater or equal to that.
 * If only maxKm is specified, will search for all vehicles with odometerKm smaller or equal to that.
 * If both are specified, will search for all vehicles with odometer between that interval, both
 * ends included.
 *
 * Note:
 * 1. If a vehicle has not specified odometer, it will not match this search.
 * 2. If minKm > maxKm, will not match anything.
 * 3. Passing 0 as value is equivalent to not setting it. i.e. minKm = 0 is equivalent to not setting minKm
 */
struct OdometerFilter {
    1: optional i32 minKm
    2: optional i32 maxKm
}

/*
 * DynamicsFilter is the filter on vehicle dynamics.
 */
struct DynamicsFilter {
    1: optional OdometerFilter odometer
}

/*
 * AttributesFilter is the filter for vehicle attributes.
 */
struct AttributesFilter {
    /**
     * inventoryStatus is the string to match on vehicle's inventory status.
     * Will match vehicles with same inventory status.
     */
    1: optional string inventoryStatus
}

/**
 * SelfDrivingFilter is used to filter by vehicle self driving properties
 */
struct SelfDrivingFilter {
  /**
   * filter by whether a vehicle is self driving or not
   *
   * Note: this filter partitions all vehicle data in 2, so only use
   * this filter in conjunction with other filters.
   */
  1: optional bool isSelfDriving,
  /**
   * filter by unique match for SDV alias
   *
   * uniqueness is determined by normalizing the alias to only alphanumeric
   * characters and then performing an exact match
   **/
  2: optional string vehicleAlias,
  /** filter by exact match for SDV vendor */
  3: optional SelfDrivingVendor vendor,
  /** filter by exact match for Populous driver account UUID for SDV */
  4: optional UUID fakeDriverUUID,
}

/**
 * The VehicleSearchFilters specifies multiple search filters. This is passed to various search
 * vehicle endpoints and vehicles matching search criteria will be returned.
 *
 * Note:
 * 1. There are three search endpoints:
 *    searchVehicles() is for single search, if you expect number of result is smaller than 1000.
 *    searchVehiclesCohort() is for cohort search. This is used for fetch large number of vehicles.
 *    Each call to searchVehiclesCohort() will return a batch of vehicles. Calling this endpoint
 *    multiple times to fetch all results. For more detail, see this endpoint's documentation.
 * 2. All filters are ANDed together.
 * 3. There are filters taking a list of values. See their documentation on how those values are
 *    ANDed or ORed together.
 * 4. Certain filters support special functionality (regular expression, wildcard, numeric
 *    comparison etc..). Check their documentation respectively.
 * 5. All strings here will be normalized to lower case.
 */
struct VehicleSearchFilters {
    // REMOVED 1: optional list<UUID> driverUUIDs;

    /** licensePlate search filter
     * a) It's not a wildcard search, so search term like AB?D*F will not work
     *    for wildcard purpose.
     *
     * b) It is a partial search so you can pass in any part of the license.
     *   i)   If you intend to look for license plate 'abc123' you can use terms
     *        such as 'abc123', 'abc', 'bc12' etc.
     *
     * c) It accepts any character and will return license with special characters.
     *   i)   Special characters will be stripped away in both search terms
     *        and the index.
     *        Therefore using 'a-b-c' when looking for 'a-b-c' will work.
     *        However it will also return plates such as 'abc' and 'ab-c'
     *        (because the index strips '-' away)
     *        so try to be as specific as you can to narrow down the results.
     *   ii)  Foreign characters will be retained in both the search and index,
     *        To look for '<non ascii char>abc', one can simply use '<non ascii char>abc' as search term
     *        because the foreign char will not be stripped in the index.
     *   iii) If you feel strongly about having an exact match field, please
     *        reach out to the vehicles team.
     */
    2: optional string licensePlate;
    3: optional i64 (js.type = "Long") territoryID; /** renamed from cityID */
    /**
     * Score is a value [1-5] indicating whether a vehicle is allowed to go online.
     * The value is an indicator of vehicle compliance.
     *
     * 3, 4, 5: vehicle can go online depending on the city
     * 2: automatically drops here when docs are expired (automatically increases once docs are approved)
     * 1: manually deactivated by support agents (who can also set score to any value)
     * 0: new vehicle
     */
    4: optional NumericFilterWithOperator score;
    5: optional list<i64> vehicleCategoryIDs;
    // REMOVED 6: optional UUID territoryUUID;

    /**
     * Tag search does not support regular expression. Will return results
     * matching ANY of following tags. No regex allowed.
     */
    7: optional list<string> tags;
    /**
     * Use this filter if you really want a quick way to multi fetch vehicles.
     * We may choose to retire this filter in the future and create a proper
     * multi get endpoint as replacement.
     * For now if you want to use this filter please do NOT combine with other filters.
     * This filter is also NOT subject to the freshness delay of the search endpoints
     * because you already know the uuids.
     */
    8: optional list<UUID> vehicleUUIDs;
    /**
     * Deprecated. DO NOT USE
     */
    9: optional NumericFilterWithOperator vehicleCategoryID;
    10: optional bool countOnly;
    /**
     * Deprecated. DO NOT USE
     */
    11: optional i64 vehicleTypeID;
    12: optional bool includeDeleted;
    /**
     * Negative tags. Will remove results matching ANY of following
     * tags. No regex allowed.
     */
    13: optional list<string> negativeTags;

    14: optional ModelFilters modelFilters;
    15: optional YearFilters yearFilters;
    16: optional string vin;
    17: optional list<UUID> ownerUUIDs;
    /**
     * This filter is not currently supported. If you have a use case for this please
     * reach out to the vehicles team. If you want to use this filter by itself only,
     * please use getVehicleAssociationsForEntity or getAssociationsForVehicle.
     */
    18: optional list<AssociationFilter> associations;

    /** licensePlateExpiration specifies expiration date filtering for license */
    19: optional LicensePlateExpirationFilter licensePlateExpiration;

    /** dynamics specifies filtering on vehicle dynamics */
    20: optional DynamicsFilter dynamics;

    /**
     * This filter is not currently supported. If you have a use case for this please
     * reach out to the vehicles team.
     */
    21: optional list<Device> devices;

    /** attributes specifies filtering on vehicle attributes */
    22: optional AttributesFilter attributes;

    // REMOVE 23: optional string licensePlateRegexp;

    /** filter on vehicle self driving info */
    24: optional SelfDrivingFilter selfDriving;
}

struct VehicleLicensePlate {
    1: required string value;
    2: optional string state;
    // REMOVED 3: optional UUID countryUUID;
    4: optional string category;
    5: optional string countryISO;
    6: optional DATETIME expiration;
}

struct VehicleIdentity {
    /**
    * VIN for the vehicle. Usually full 17 characters. (last 6 digit partial VINs also allowed)
    */
    1: optional string VIN;
    2: optional VehicleLicensePlate licensePlate;
}

struct VehicleFlavorInfo {
    1: optional string make;
    2: optional string model;
    3: required i16    year;
    /** trim is a version of a model (ex. Sport Edition, Hybrid, Eco) */
    4: optional string trim;
    /** not used */
    5: optional string style;
    6: optional i64 (js.type = "Long") makeID;
    7: optional i64 (js.type = "Long") modelID;
    /** passenger seating capacity (i.e. not including driver)
     *  This field, if set, will be used for the capacity value of the VehicleModel struct
     *  when viewing, or searching for a vehicle this field is specified on
     */
    8: optional i16 capacityOverride;
    /**  This field, if set, will be used for the imageUrl value of the Vehicle struct
     *  when viewing, or searching for a vehicle this field is specified on
     */
    9: optional string imageUrlOverride;
}

struct VehicleActivation {
    /**
     * Score is a value [1-5] indicating whether a vehicle is allowed to go online.
     * The value is an indicator of vehicle compliance.
     *
     * 3, 4, 5: vehicle can go online depending on the city
     * 2: automatically drops here when docs are expired (automatically increases once docs are approved)
     * 1: manually deactivated by support agents (who can also set score to any value)
     * 0: new vehicle
     */
    1: optional i16 score;
    // REMOVED 2: optional string activationState; // This field is never used
}

struct VehicleDetail {
    1: optional UUID firstVehicleTripUUID;
    2: optional bool hasSelectedVehicleSound;
    // REMOVED 3: optional i16 cityID;
    4: optional UUID territoryUUID; // TODO make it optional before it can be removed
    /**
     * driverUUID is deprecated in favor of ownerUUID - while required, this field
     * must be set to "" if ownerUUID is supplied
     */
    5: required UUID driverUUID;
    // REMOVED 6: optional string mobileNumber;
    // REMOVED 7: optional UUID mobileCountryUUID;
    8: optional i64 territoryID;
    /**
     * ownerUUID represents ownership, either by person or organization, and should be used
     * by new consumers
     */
    9: optional UUID ownerUUID;
}

/**
 * SelfDrivingInfo models self driving vehicle data
 */
struct SelfDrivingInfo {
    /** name used by safety operators to find a physical vehicle */
    1: optional string vehicleAlias;
    /** used to categorize vehicles from different OEMs */
    2: optional SelfDrivingVendor vendor;
    /** Populous UUID for the vehicle's fake driver account */
    3: optional UUID fakeDriverUUID;
    /** unique identifier for referencing the sdv */
    4: optional string sdvIdentifier;
}

/**
 * NOTE: enum does not need reserved fields, we only return association types explicitly
 * specified by consumers.
 */
enum AssociationTypeName {
    FLEET_DRIVER_ASSIGNMENT = 1
    RENTER = 2
    FINANCIER = 3
    CONTRACT_DEALERSHIP = 4
    LOCATION_DEALERSHIP = 5
}

struct VehicleAssociation {
    1: required UUID vehicleUUID
    2: required UUID entityUUID
    /**
     * Always specified, left optional for potential future migrations
     */
    3: optional AssociationTypeName associationType
    /**
     * hydrated on search request only
     */
    4: optional DATETIME associatedAt
}

struct VehicleAttributes {
    1: optional string inventoryStatus;
}

struct Vehicle {
    1: optional UUID uuid;
    2: required VehicleDetail detail;
    3: optional VehicleIdentity identity;
    4: required VehicleActivation activation;
    5: required VehicleFlavorInfo flavor;
    6: optional ColorInfo color;
    /** This value can be overridden if the imageUrlOverride field is set on the VehicleFlavorInfo struct
     *  resulting in a different value for this field than what is shown normally
     */
    7: optional string imageUrl;
    8: optional list<string> tags;
    9: optional list<VehicleTrait> traits;
    11: optional i64 id;
    12: optional i64 categoryID;
    13: optional i64 instanceID;
    14: optional Changes changes;
    15: optional map<string, string> specs;
    16: optional i64 typeID;
    // REMOVED 17: optional string exteriorColor;
    // REMOVED 18: optional string interiorColor;
    19: optional VehicleMake vehicleMake;
    20: optional VehicleModel vehicleModel;
    21: optional VehicleAttributes attributes;
    22: optional list<Device> devices;
    23: optional SelfDrivingInfo selfDriving;
}

struct VehicleTag {
    1: optional UUID vehicleUUID;
    2: optional string name;
    3: optional Changes changes;
}

struct VehicleSearchResult {
    1: required list<Vehicle> items;
    2: optional PagingResult nextPage;
}

struct VehiclesOwnedSearchFilters {
    1: optional UUID ownerUUID;
}

struct VehicleSearchCohortResult {
    1: optional list<Vehicle> items;
    2: optional CohortResult nextCohort;
}

struct AuthorizedDriversResults {
    1: optional list<UUID> driverUUIDs;
}

struct AuthorizedDriversRequest {
    1: optional UUID vehicleUUID;
}

struct IsAuthorizedToDriveRequest {
    /** The prospective driver */
    1: optional UUID driverUUID
    /** The vehicle that would be driven */
    2: optional UUID vehicleUUID
}

struct IsAuthorizedToDriveResult {
    1: optional bool isAuthorized
    /** mainly for debugging -- contains a helpful string explaining why the driver is, or is not, authorized to drive the vehicle. */
    2: optional string reason
}

struct AddAssociationToVehicleRequest {
    1: required UUID vehicleUUID
    2: required UUID entityUUID
    /**
     * Must be specified, left optional for potential future migrations
     */
    3: optional AssociationTypeName associationType
}

struct RemoveAssociationFromVehicleRequest {
    1: required UUID vehicleUUID
    2: required UUID entityUUID
    /**
     * Must be specified, left optional for potential future migrations
     */
    3: optional AssociationTypeName associationType
}

struct GetAssociationsForVehicleRequest {
    1: required UUID vehicleUUID
    /**
     * Which types of associations to return.
     * Must be specified, left optional for potential future migrations
     */
    2: optional list<AssociationTypeName> associationTypes
}

struct GetAssociationsForVehiclesRequest {
    1: required list<UUID> vehicleUUIDs
    /**
     * Which types of associations to return.
     * Must be specified, left optional for potential future migrations
     */
    2: optional list<AssociationTypeName> associationTypes
}

struct GetVehicleAssociationsForEntitiesRequest {
    1: required list<UUID> entityUUIDs
    /**
     * Which types of associations to return.
     * Must be specified, left optional for potential future migrations
     */
    2: optional list<AssociationTypeName> associationTypes
}

struct GetVehicleAssociationsForEntityRequest {
    1: required UUID entityUUID
    /**
     * Which types of associations to return.
     * Must be specified, left optional for potential future migrations
     */
    2: optional list<AssociationTypeName> associationTypes
}

struct AuditDiffField {
    1: optional string valueOld;
    2: optional string valueNew;
}

/**
 * VehicleDiff represents a set of historical changes made to
 * a vehicle.
 *
 * Used by GetVehicleAuditTrail
 */
struct VehicleAuditDiff {
    1: optional UUID modifiedBy;
    2: optional DATETIME modifiedAt;
    /**
     * 'CREATED', 'UPDATED', and 'DELETED'
     */
    3: optional string modificationType;
    4: optional map<string, AuditDiffField> fieldsModified;
    5: optional string modifiedByService;
}

struct VehicleGpsDeviceInfo {
    1: optional string gpsVendorName;
    2: optional string gpsDeviceID;
    3: optional string simNumber;
    4: optional string clientIdentifier;
}

struct GetVehicleInfoByGpsDeviceIDRequest {
    1: optional string gpsVendorName;
    2: optional string gpsDeviceID;
}

struct GetVehicleInfoByGpsDeviceIDResponse {
    1: optional UUID vehicleUUID;
    // REMOVED 2: optional UUID driverUUID;
    3: optional i64 cityID;
    4: optional string clientIdentifier;
    5: optional UUID ownerUUID;
}

/** ColorOption is an option object for color selection */
struct ColorOption {
       1: required string hex
       2: required string name
       /**
        * Rosetta translation key for color name
        * ex. "Colors.dark_blue" found here https://rosetta.uberinternal.com/rosetta/repos/vehicles/keys/Colors.dark_blue/translations
        */
       3: required string nameTranslationKey
}

/* TrimOption is an option object for trim selection,
 * each holding a list of color options.
 */
struct TrimOption {
       1: required string displayName
       2: required list<ColorOption> options
       3: required i64 (js.type = "Long") makeID
       4: required i64 (js.type = "Long") modelID
       /** trim is a version of a model (ex. Sport Edition, Hybrid, Eco) */
       5: optional string trim
}

/*
 * TrimColorOptionsRequest holds the params needed for vehicles service to return trim color form
 * 1. If you have make/model(/year) info, just leave out vehicleUUID and pass make/model/year in.
 * where year can be left out or set to 0 if you don't know about year.
 * You can also leave out year on purpose to get more trim options.
 * If you don't have make/model/year, you can leave them out and only pass vehicleUUID and
 * we will look them up for you.
 *
 * 2. If you pass in countryISO we will serve country specific trim/color contents.
 * For now the variation of contents only involve whether to return multiple trim choices,
 * for non-US markets where vehicle trim availability is obviously different.
 * If you leave it undefined/empty/invalid, it will be ignored and the US trim/color selections
 * contents will be served.
 */
struct TrimColorOptionsRequest {
       1: optional UUID vehicleUUID
       2: optional i64 (js.type = "Long") makeID
       3: optional i64 (js.type = "Long") modelID
       4: optional i16 year
       // REMOVED 5: optional bool skipTrim
       6: optional string countryISO
}

/*
 * AddSecondaryVehicleRequest holds the params for creating secondary vehicle for a given primary
 * If you specify licensePlate it will be the licensePlate value for the secondary vehicle,
 * otherwise it will be added with the same license plate string as primary,
 * which can then change with a follow up update RPC call to updateVehicleIdentity endpoint.
*/
struct AddSecondaryVehicleRequest {
       1: required UUID primaryUUID
       2: optional string licensePlate
}

struct VehicleTraitList {
    1: required list<VehicleTrait> traits;
}

struct Location {
    1: required double latitude
    2: required double longitude
    3: required DATETIME recordedAt
}

struct FuelLevel {
    1: required i16 level
    2: required DATETIME recordedAt
}

struct Odometer {
    1: required i32 odometerKm
    2: required DATETIME recordedAt
}

struct VehicleDynamics {
    1: optional Location location
    2: optional FuelLevel fuelLevel
    3: optional Odometer odometer
}

struct GetVehicleDynamicsRequest {
    1: required UUID vehicleUUID
}

struct UpdateVehicleDynamicsRequest {
    1: optional UUID vehicleUUID
    2: optional VehicleDynamics dynamics
}

struct UpdateVehicleSelfDrivingRequest {
    1: optional UUID vehicleUUID
    2: optional SelfDrivingInfo selfDrivingInfo
}

struct GetSelfDrivingVehicleRequest {
    1: optional string sdvIdentifier
}

struct GetSelfDrivingVehicleResponse {
    1: optional Vehicle vehicle
}

struct DebugVehicleImageRequest {
    1: optional UUID vehicleUUID
    2: optional string overrideColor
    3: optional bool allowGreyscaleDeviation
}

struct DebugVehicleImageResponse {
    /** flavors is a list of all matching flavor-images sorted by highest score first */
    1: optional list<VehicleFlavor> flavors
}

//
// Exceptions
//

exception ServiceError {
    1: required string code
    2: optional string message
}

struct Note {
    1: required string domain
    2: required UUID authorUUID
    3: required string content
    4: required DATETIME timestamp
}

struct AddNoteRequest {
    1: required UUID vehicleUUID
    2: required string domain
    3: required UUID authorUUID
    4: required string content
}

struct GetNoteRequest {
    1: required UUID vehicleUUID
    2: required string domain
}


//
// Vehicle Service
//

service VehicleService
{

    bool health()

    // vehicle catalog management
    VehicleModel createVehicleModel(1:VehicleModelOptions options) throws (1:ServiceError err)
    VehicleModel updateVehicleModel(1:VehicleModelOptions options) throws (1:ServiceError err)
    bool deleteVehicleMakeByID(1: i64 makeID) throws (1:ServiceError err)
    bool deleteVehicleModel(1: string make, 2: string model) throws (1:ServiceError err)
    bool deleteVehicleModelByID(1: i64 modelID) throws (1:ServiceError err)

    // makes
    VehicleMakeSearchResult getVehicleMakes()  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleMake getVehicleMake(1:i64 makeID)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleMake getVehicleMakeByName(1:string makeName)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    // models
    VehicleModelSearchResult getVehicleModels(1:string make)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleModelSearchResult getVehicleModelsByMakeID(1:i64 makeID)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleModel getVehicleModel(1:i64 modelID)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleModel getVehicleModelByName(1:string make, 2:string model)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    list<string> getVehicleFormFactors() throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    // flavors
    VehicleFlavor addVehicleFlavor(1:VehicleFlavorOptions options)  throws (1:ServiceError err)
    bool addVehicleFlavorImage(1: UUID id, 2: map<string, string> images) throws (1:ServiceError err)
    bool deleteVehicleFlavor(1:UUID id)  throws (1:ServiceError err)
    VehicleFlavorSearchResult searchVehicleFlavorsV2(1: FlavorSearchRequest request) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    // traits
    VehicleTraitSearchResult getVehicleTraits()  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleTrait getVehicleTraitByID(1:UUID id)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleTrait getVehicleTraitByName(1:string name)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleTrait addVehicleTrait(1:string name, 2:string description)  throws (1:ServiceError err)
    VehicleTrait updateVehicleTrait(1:UUID id, 2:string name, 3:string description)  throws (1:ServiceError err)
    bool deleteVehicleTrait(1:UUID id)  throws (1:ServiceError err)

    // Vehicle Info by GPS device info
    GetVehicleInfoByGpsDeviceIDResponse getVehicleInfoByGpsDeviceID(1:GetVehicleInfoByGpsDeviceIDRequest request) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    VehicleGpsDeviceInfo getVehicleGpsDeviceInfo(1:UUID id) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    // Audit trail
    list<VehicleAuditDiff> getVehicleAuditTrail(1:UUID vehicleUUID) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    // searchVehicles has 10s p99 data freshness delay
    VehicleSearchResult searchVehicles(1:VehicleSearchFilters filters, 2:PagingOption options)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    // cohort search endpoints
    // subject to a 10s p99 data freshness delay
    /**
     * The cohort search is the efficient way to bulk fetch large amount of vehicles.
     * How it is used:
     * 1. In the first request, pass in your search filters and desired max size per response. We will remember all the context for you, once the first request is serviced by us. A nextToken will
     *    be returned as part of the response, as well as first batch of results.
     * 2. You need to issue subsequent requests to fetch your search results. Use the nextToken from your previous response in your next request, and we will return next batch of
     *    data, and a new nextToken.
     * 3. Keep doing (2) until there's 0 result returned.
     *
     * Note:
     * 1. No sorting is supported.
     * 2. Number of vehicles per batch may not be deterministic, but will not exceed the max size in first request.
     * 3. The first request will honor search filters, options.limit and options.TimeoutSeconds. All subsequenty requests are to fetch results matching
     *    search filters in first request, and will honor options.cohortToken, options.timeoutSeconds, and first request's options.limit.
     *    'First request' means cohortToken is empty.
     * 4. The search result set is determined by the time first request is served. Subsequent requests will fetch a snapshot of
     *    data at that time. If vehicles satisfying search criteria are added after first request is served, they will not show
     *    up in final result set.
     * 5. Once there's 0 result returned, you have retrieved all vehicles.
     *
     * Inside vehicles service, this is backed by Scrolled search in Elastic search (powered by ObjectSearch). More detail can be found at:
     * https://www.elastic.co/guide/en/elasticsearch/reference/1.7/search-request-scroll.html
     */
    VehicleSearchCohortResult searchVehiclesCohort(1:VehicleSearchFilters filters, 2:CohortOption options)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    /**
     * The search endpoint for owned vehicles.
     * This endpoint is only meant for consumers who need high freshness on owner searches.
     * This endpoint has high freshness and is only subject to the same freshness as
     * synchronously updated UDR secondary index.
     * The way to query this endpoint is send no token for the first page. For the subsequent
     * pages you should keep sending us the token from the previous page's response.
     * until the nextCohort is empty, or when the token is empty.
     * Page size defaults to 1000 if you don't specify any.
     */
    VehicleSearchCohortResult searchVehiclesOwned(1:VehiclesOwnedSearchFilters filters, 2:CohortOption options) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    Vehicle getVehicle(1:UUID id)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    /**
    * Gets SDVs that meet certain criteria
    * **/
    GetSelfDrivingVehicleResponse getSelfDrivingVehicle(1: GetSelfDrivingVehicleRequest request) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    Vehicle addVehicle(1:Vehicle vehicle)  throws (1:ServiceError err)

    /**
     * addSecondaryVehicleForPrimaryVehicle creates a brand new secondary vehicle for a given primary vehicle,
     * if the primary vehicle is a valid primary vehicle.
     * Everything inside the secondary vehicle will be the same except for license plate and traits.
     */
    Vehicle addSecondaryVehicleForPrimaryVehicle(1:AddSecondaryVehicleRequest request)  throws (1:ServiceError err)

    bool deleteVehicle(1:UUID id)  throws (1:ServiceError err)

    Vehicle updateVehicleDetail(1:UUID vehicleUUID, 2:VehicleDetail detail)  throws (1:ServiceError err)
    Vehicle updateVehicleIdentity(1:UUID vehicleUUID, 2:VehicleIdentity identity)  throws (1:ServiceError err)
    Vehicle updateVehicleActivation(1:UUID vehicleUUID, 2:VehicleActivation activation)  throws (1:ServiceError err)
    Vehicle updateVehicleFlavor(1:UUID vehicleUUID, 2:VehicleFlavorInfo flavor)  throws (1:ServiceError err)
    Vehicle updateVehicleColor(1:UUID vehicleUUID, 2:ColorInfo color)  throws (1:ServiceError err)
    /** Since VehicleGpsDeviceInfo is not part of Vehicle, this doesn't return Vehicle */
    void updateVehicleGpsDeviceInfo(1:UUID vehicleUUID, 2:VehicleGpsDeviceInfo gpsDeviceInfo) throws (1:ServiceError err)
    Vehicle updateVehicleAttributes(1:UUID vehicleUUID, 2:VehicleAttributes attributes) throws (1:ServiceError err)
    Vehicle updateVehicleSelfDriving(1:UpdateVehicleSelfDrivingRequest request) throws (1:ServiceError err)

    /*
     * Add a given device to a vehicle. Adding a device of same device type of existing devices on a vehicle will result in error.
     * Concurrent write concern: if there are concurrent writes to vehicle service on a vehicle with same device type, both may
     * succeed but only one of them will be persisted.
     * Therefore, if you are performing bulk vehicle device modification operation, make sure you are ok with the limitation above, or wait for
     * your last request to complete before next request.
     */
    Vehicle addDeviceToVehicle(1: AddDeviceToVehicleRequest req) throws(1:ServiceError err)
    /*
     * Delete a device from a vehicle. If no such device is found, will return error.
     * Concurrent write concern: if there are concurrent writes to vehicle service on a vehicle with same device type, both may
     * succeed but only one of them will be persisted.
     * Therefore, if you are performing bulk vehicle device modification operation, make sure you are ok with the limitation above, or wait for
     * your last request to complete before next request.
     */
    Vehicle deleteDeviceFromVehicle(1: DeleteDeviceFromVehicleRequest req) throws(1:ServiceError err)

    void addAssociationToVehicle(1: AddAssociationToVehicleRequest request) throws (1:ServiceError err)
    void removeAssociationFromVehicle(1: RemoveAssociationFromVehicleRequest request) throws (1:ServiceError err)
    list<VehicleAssociation> getAssociationsForVehicle(1: GetAssociationsForVehicleRequest request) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    /**
     * Returns map from vehicleUUID -> list of associations for that vehicle.
     * Limit: 100 vehicleUUIDs per request.
     */
    map<UUID, list<VehicleAssociation>> getAssociationsForVehicles(1: GetAssociationsForVehiclesRequest request) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    list<VehicleAssociation> getVehicleAssociationsForEntity(1: GetVehicleAssociationsForEntityRequest request) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    /**
     * Returns map from entityUUID -> list of associations for that entity.
     * Limit: 100 entityUUIDs per request.
     */
    map<UUID, list<VehicleAssociation>> getVehicleAssociationsForEntities(1: GetVehicleAssociationsForEntitiesRequest request) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    Vehicle addTagToVehicle(1:UUID vehicleUUID, 2: string name)  throws (1:ServiceError err)
    bool deleteTagFromVehicle(1:UUID vehicleUUID, 2: string name)  throws (1:ServiceError err)

    Vehicle addTraitToVehicle(1:UUID vehicleUUID, 2: UUID vehicleTraitUUID)  throws (1:ServiceError err)
    bool deleteTraitFromVehicle(1:UUID vehicleUUID, 2: UUID vehicleTraitUUID)  throws (1:ServiceError err)
    VehicleTraitList getTraitsForVehicle(1:UUID vehicleUUID)  throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    Vehicle setSpecOnVehicle(1:UUID vehicleUUID, 2: string key, 3: string value)  throws (1:ServiceError err)
    bool deleteSpecFromVehicle(1:UUID vehicleUUID, 2: string key)  throws (1:ServiceError err)

    bool unsetVehicleCapacityOverride(1:UUID vehicleUUID)  throws (1:ServiceError err)
    bool unsetVehicleImageURLOverride(1:UUID vehicleUUID)  throws (1:ServiceError err)

    /*
     * getSimpleColors returns a redefined list of simple color objects. The list is configurable by vehicles team
     * so it's not guaranteed to always stay the same.
    */
    list<SimpleColor> getSimpleColors() throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    /*
     * getTrimColorOptions returns a list of trim options for constructing the style/color selector in the driver app.
     */
    list<TrimOption> getTrimColorOptions(1:TrimColorOptionsRequest req) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    /*
     * shouldPromptForColorSelector returns a boolean of whether we should prompt driver for vehicle color.
     */
    bool shouldPromptForColorSelector(1: UUID vehicleUUID) throws (1:ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    VehicleDynamics updateVehicleDynamics(1:UpdateVehicleDynamicsRequest request)  throws (1:ServiceError err)
    VehicleDynamics getVehicleDynamics(1:GetVehicleDynamicsRequest request)  throws (1:ServiceError err)


    /**
     * searchVehiclesAuthorizedToDrive returns paged results of vehicle objects that a certain
     * entity (driver/partner) is authorized to drive. The list of vehicles may contain
     * vehicles directly owned by the entity or its employer, and vehicles
     * that are associated to the entity in various ways such as rental and fleet assignment.
     * A straightfoward way of thinking what this endpoint returns is all the vehicles
     * visible to a driver when going online, disregarding the non-driver-vehicle
     * relational criteria, such as scores etc.
     *
     * If requested entity UUID is not a driver, you will get an error.
     *
     * Note:
     * 1. It will not return vehicles that are deleted by the time of the first query.
     * Please check the documentation above for searchVehiclesCohort for behaviors
     * regarding sorting and paging.
     *
     * 2. The total count in the cohort result is not guaranteed to be accurate.
     * DO NOT USE THAT NUMBER!
     * To tell if the last page was returned, you can either check
     * the size of the returned vehicles == 0, or that the nextCohort or nextToken returns null
     *
     * 3. There is a chance you might get dup vehicles,
     * but you will not miss vehicles that should be returned
     *
     * 4. The size of returned items can be anywhere between 1 - specified limit.
    */
    VehicleSearchCohortResult searchVehiclesAuthorizedToDrive(1:AuthorizedToDriveFilters filters, 2:CohortOption options) throws (1: ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    /*
     * getAuthorizedDriversByVehicle returns a list of driver uuids who are authorized to
     * drive the given vehicle. It will be a reverse lookup for searchVehiclesAuthorizedToDrive
     * in case you need to know who are eligible to drive this vehicle, including associated drivers.
     * The owner is also treated as an authorized driver.
     * The SLA isn't going to be great for vehicles owned by large partners
     * because there is a series of ugroup RPC per each driver
     * under the partner and there is no good way to avoid it.
     */
    AuthorizedDriversResults getAuthorizedDriversByVehicle(1:AuthorizedDriversRequest request) throws (1: ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
    /*
     * isAuthorizedToDrive takes in one user and one vehicle and returns true if that user is authorized
     * to drive that vehicle. Uses the same authorization logic as searchVehiclesAuthorizedToDrive.
     */
    IsAuthorizedToDriveResult isAuthorizedToDrive(1:IsAuthorizedToDriveRequest request) throws (1: ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")

    /**
     *  Manage domain-specific notes, with history.
     *
     * addNoteToVehicle() adds a single note, append-only style, to the specified domain.
     *     The note is timestamped upon addition for later sorting.
     * getLatestNoteFromVehicle() retrieves the latest note for the specified domain
     * getAllNotesFromVehicle() retrieves all notes for the specified domain,
     *    ordered by addition time, most recent first
     */
    bool addNoteToVehicle(1: AddNoteRequest request) throws (1:ServiceError err)
    Note getLatestNoteFromVehicle(1: GetNoteRequest request) throws (1:ServiceError err)
    list<Note> getAllNotesFromVehicle(1: GetNoteRequest request) throws (1:ServiceError err)

    /**
     *  Identifies possible images based on a the vehicle flavor.
     *  Results are sorted from lowest score (best match) to highest score.
     *
     *  NOTE: This endpoint is used for internal debugging purposes only.
     */
    DebugVehicleImageResponse debugVehicleImage(1: DebugVehicleImageRequest request) throws (1: ServiceError err) (cerberus.enabled = "true", cerberus.type = "read")
}
